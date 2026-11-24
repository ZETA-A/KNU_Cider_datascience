"""
- 타깃: log(연평균 방문자 수). 변수 변환만 했을 뿐 모델은 일반 선형회귀다.
  변환 없이 적합하면 인구가 적고 먼 군의 기대 방문자가 음수로 나오고,
  대도시 숫자에 맞춰진 직선 때문에 지역 비교가 왜곡된다.
- 규모 변수(인구·면적)도 로그를 씌운다. 계수는 '탄력성'(1% 증가 → b% 변화)이다.
- 나머지 변수는 원 단위 그대로이며 계수는 '1단위 증가 → (e^b - 1)×100 % 변화'다.
"""

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.preprocessing import StandardScaler
from sklearn.utils import resample

TARGET = 'log_visitors'
N_BOOTSTRAP = 2000
SEED = 42

# 지자체가 바꿀 수 없는 구조적 조건
STRUCTURAL = {
    'log_population': '인구(log)',
    'log_area': '면적(log)',
    'seoul_distance_km': '서울시청 직선거리(km)',
    'is_coastal': '해안 여부(0/1)',
    'mean_temperature_c': '연평균기온(℃)',
}

# 지자체가 정책으로 바꿀 수 있는 시설·관광 자원
# 음식점 수는 인구와 거의 같은 정보(상관계수 0.91)이고 방문의 결과일 가능성이 커 뺀다.
CONTROLLABLE = {
    'planned_festival_count': '축제 수',
    'accommodation_count': '숙박업소 수',
    'cultural_facility_count': '문화기반시설 수',
    'known_active_designations': '지정 문화유산 수',
    'total_resource_count': '관광자원 수(TourAPI)',
    'bus_terminal_count': '버스터미널 수',
    'ic_count': '고속도로 IC 수',
    'ktx_station_count': 'KTX·SRT역 수',
}

LABELS = {**STRUCTURAL, **CONTROLLABLE}
LOG_INPUTS = {'log_population', 'log_area'}


def to_pct(column, coef):
    """계수를 '방문자 몇 % 변화'로 바꾼다."""
    if column in LOG_INPUTS:
        return coef
    return (np.exp(coef) - 1) * 100


def interpret(column, coef):
    if column in LOG_INPUTS:
        return f'1% 증가 → 방문자 {coef:+.2f}%'
    return f'1단위 증가 → 방문자 {to_pct(column, coef):+.2f}%'


def bootstrap_coefs(X, y):
    """지역을 복원추출해 다시 적합한 계수들 (N_BOOTSTRAP × 변수 수)."""
    coefs = np.empty((N_BOOTSTRAP, X.shape[1]))
    for i in range(N_BOOTSTRAP):
        Xb, yb = resample(X, y, random_state=SEED + i)
        coefs[i] = LinearRegression().fit(Xb, yb).coef_
    return coefs


def fit_linear(data, target, columns, name):
    """선형회귀 적합 + 계수표 + 성능 요약."""
    X = data[columns].to_numpy(dtype=float)
    y = data[target].to_numpy(dtype=float)
    model = LinearRegression().fit(X, y)
    pred = model.predict(X)

    # 표준화 계수: X와 y를 평균 0, 표준편차 1로 바꾼 뒤 다시 적합한 계수
    Xs = StandardScaler().fit_transform(X)
    ys = StandardScaler().fit_transform(y.reshape(-1, 1)).ravel()
    std_coef = LinearRegression().fit(Xs, ys).coef_

    boot = bootstrap_coefs(X, y)
    low, high = np.percentile(boot, [2.5, 97.5], axis=0)
    # 부트스트랩 계수 중 0의 반대편에 놓인 비율 × 2 (양측)
    boot_p = np.minimum(2 * np.minimum((boot <= 0).mean(axis=0), (boot >= 0).mean(axis=0)), 1)

    rows = []
    for j, col in enumerate(columns):
        rows.append({
            'variable': col,
            'label': LABELS[col],
            'group': '구조' if col in STRUCTURAL else '통제가능',
            'coef': model.coef_[j],
            'interpretation': interpret(col, model.coef_[j]),
            'ci_low': low[j],
            'ci_high': high[j],
            'ci_pct': f'{to_pct(col, low[j]):+.2f}% ~ {to_pct(col, high[j]):+.2f}%',
            'significant': bool(low[j] > 0 or high[j] < 0),
            'bootstrap_p': boot_p[j],
            'standardized_coef': std_coef[j],
        })
    table = pd.DataFrame(rows)

    n, k = X.shape
    r2 = r2_score(y, pred)
    summary = {
        'model': name,
        'n': n,
        'r2': r2,
        'adj_r2': 1 - (1 - r2) * (n - 1) / (n - k - 1),
        'rmse': root_mean_squared_error(y, pred),
        'mae': mean_absolute_error(y, pred),
    }
    return model, pred, table, summary


def model_a(data):
    """방안 A: 구조 + 통제가능 변수를 모두 넣은 선형회귀."""
    columns = list(STRUCTURAL) + list(CONTROLLABLE)
    model, _, table, summary = fit_linear(data, TARGET, columns, 'A_전체')
    return model, table, summary


def model_b(data):
    """방안 B: 구조 변수로 기대 방문자를 구하고, 그 차이를 통제가능 변수로 설명한다."""
    base_cols = list(STRUCTURAL)
    base, pred, base_table, base_summary = fit_linear(data, TARGET, base_cols, 'B1_구조기준선')
    residual = data[TARGET].to_numpy() - pred

    ranking = data[['region_code', 'province', 'region', 'visitors_10k']].copy()
    # 로그 예측을 원 단위로 되돌린다(항상 양수). 잔차 e는 '실제/기대 = e^e'를 뜻한다.
    ranking['expected_10k'] = np.exp(pred)
    ranking['gap_10k'] = ranking['visitors_10k'] - ranking['expected_10k']
    ranking['gap_pct'] = (np.exp(residual) - 1) * 100
    ranking['log_residual'] = residual
    ranking['gap_rank'] = ranking['log_residual'].rank(ascending=False).astype(int)
    ranking = ranking.sort_values('log_residual', ascending=False)

    gap_data = data.assign(log_residual=residual)
    _, _, gap_table, gap_summary = fit_linear(gap_data, 'log_residual', list(CONTROLLABLE), 'B2_잔차설명')

    tables = {'B1_baseline': base_table, 'B2_gap': gap_table}
    return base, ranking, tables, [base_summary, gap_summary]
