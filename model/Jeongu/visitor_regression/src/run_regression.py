"""방문자 수 선형회귀 분석 실행 진입점.

저장소 루트에서: python3 model/Jeongu/visitor_regression/src/run_regression.py
결과는 model/Jeongu/visitor_regression/result/에 저장된다.
"""

import platform
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd

from functions.build_dataset import build_dataset
from functions.fit_models import model_a, model_b

OUT = Path(__file__).resolve().parents[1] / 'result'

FONT = {'Windows': 'Malgun Gothic', 'Darwin': 'AppleGothic'}.get(platform.system(), 'NanumGothic')
plt.rcParams['font.family'] = FONT
plt.rcParams['axes.unicode_minus'] = False


def short_province(name):
    """전라남도 → 전남, 경상북도 → 경북, 서울특별시 → 서울."""
    if len(name) == 4 and name.endswith('도'):
        return name[0] + name[2]
    return name[:2]


def save_csv(frame, name):
    frame.to_csv(OUT / name, index=False, encoding='utf-8-sig')


def plot_actual_vs_expected(ranking):
    fig, ax = plt.subplots(figsize=(7, 7))
    ax.scatter(ranking['expected_10k'], ranking['visitors_10k'], s=14, alpha=0.6)
    lim = [ranking[['expected_10k', 'visitors_10k']].min().min() * 0.8,
           ranking[['expected_10k', 'visitors_10k']].max().max() * 1.25]
    ax.plot(lim, lim, color='gray', linewidth=1, linestyle='--')
    ax.set_xscale('log')
    ax.set_yscale('log')
    for _, row in pd.concat([ranking.head(8), ranking.tail(8)]).iterrows():
        ax.annotate(row['region'], (row['expected_10k'], row['visitors_10k']), fontsize=8)
    ax.set_xlabel('구조 조건으로 본 기대 방문자 (만 명/년, 로그 축)')
    ax.set_ylabel('실제 방문자 (만 명/년, 로그 축)')
    ax.set_title('방안 B: 기대 대비 실제 방문자 (점선 위 = 조건 대비 초과)')
    fig.tight_layout()
    fig.savefig(OUT / 'b_actual_vs_expected.png', dpi=150)
    plt.close(fig)


def plot_gap_ranking(ranking, n=15):
    top = ranking.head(n)
    bottom = ranking.tail(n)
    both = pd.concat([top, bottom]).iloc[::-1]
    labels = both['province'].map(short_province) + ' ' + both['region']
    colors = ['#2a7ab9' if g > 0 else '#c8553d' for g in both['gap_pct']]
    fig, ax = plt.subplots(figsize=(8, 9))
    ax.barh(labels, both['gap_pct'], color=colors)
    ax.axvline(0, color='gray', linewidth=1)
    ax.set_xlabel('기대 대비 실제 방문자 (%, 0 = 기대만큼)')
    ax.set_title(f'방안 B: 조건 대비 초과 상위 {n} · 미달 하위 {n}')
    fig.tight_layout()
    fig.savefig(OUT / 'b_gap_ranking.png', dpi=150)
    plt.close(fig)


def plot_coefficients(table, name, title):
    table = table.sort_values('standardized_coef')
    colors = ['#2a7ab9' if sig else '#bbbbbb' for sig in table['significant']]
    fig, ax = plt.subplots(figsize=(7, 0.45 * len(table) + 1.5))
    ax.barh(table['label'], table['standardized_coef'], color=colors)
    ax.axvline(0, color='gray', linewidth=1)
    ax.set_xlabel('표준화 계수 (파랑 = 부트스트랩 95% 신뢰구간이 0을 포함하지 않음)')
    ax.set_title(title)
    fig.tight_layout()
    fig.savefig(OUT / name, dpi=150)
    plt.close(fig)


def main():
    OUT.mkdir(exist_ok=True)
    data = build_dataset()
    dropped = data[data.isna().any(axis=1)]
    data = data.dropna().reset_index(drop=True)
    save_csv(data, 'model_dataset.csv')

    _, a_table, a_summary = model_a(data)
    _, ranking, b_tables, b_summaries = model_b(data)

    save_csv(a_table, 'a_coefficients.csv')
    save_csv(b_tables['B1_baseline'], 'b1_baseline_coefficients.csv')
    save_csv(b_tables['B2_gap'], 'b2_gap_coefficients.csv')
    save_csv(ranking, 'b_gap_ranking.csv')
    summary = pd.DataFrame([a_summary, *b_summaries])
    save_csv(summary, 'model_summary.csv')

    plot_actual_vs_expected(ranking)
    plot_gap_ranking(ranking)
    plot_coefficients(a_table, 'a_coefficients.png', '방안 A: 전체 변수 선형회귀')
    plot_coefficients(b_tables['B2_gap'], 'b2_gap_coefficients.png', '방안 B: 조건 대비 초과분을 설명하는 변수')

    print(f'분석 지역 {len(data)}개 (결측 제외: {", ".join(dropped["region"])})')
    print(summary.round(3).to_string(index=False))
    cols = ['label', 'interpretation', 'ci_pct', 'bootstrap_p', 'standardized_coef']
    print('\n[A] 전체 모델\n', a_table[cols].round(3).to_string(index=False))
    for key, table in b_tables.items():
        print(f'\n[{key}]\n', table[cols].round(3).to_string(index=False))
    show = ['province', 'region', 'visitors_10k', 'expected_10k', 'gap_pct']
    print('\n조건 대비 초과 상위 10\n', ranking[show].head(10).round(0).to_string(index=False))
    print('\n조건 대비 미달 하위 10\n', ranking[show].tail(10).round(0).to_string(index=False))


if __name__ == '__main__':
    main()
