
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import KFold, cross_val_predict
from sklearn.pipeline import Pipeline

BASE = Path("model/daehun")
INPUT = BASE / "data/model_dataset_2025.csv"
OUTPUT = BASE / "data"

data = pd.read_csv(
    INPUT,
    dtype={"region_code": str},
    encoding="utf-8-sig"
)

if len(data) != 229 or data["region_code"].duplicated().any():
    raise ValueError("지역 수 또는 지역코드 중복을 확인하세요.")


island_regions = ["울릉군", "옹진군", "제주시", "서귀포시"]

island_mask = data["region"].isin(island_regions)

island_access_columns = [
    "driving_minutes",
    "nearest_ic_km",
    "ic_count",
    "bus_terminal_count"
]

data.loc[island_mask, island_access_columns] = np.nan

target = "total_tourist_count"

excluded = [
    "year",
    target,
    "public_transit_minutes_from_seoul",
    "seoul_bound_bus_count"
]

X = data.drop(columns=excluded)
X = X.select_dtypes(include="number").copy()
X = X.dropna(axis=1, how="all")

y = pd.to_numeric(data[target], errors="coerce")

if y.isna().any() or (y < 0).any():
    raise ValueError("관광객 수에 결측값이나 음수가 있습니다.")

model = Pipeline([
    ("imputer", SimpleImputer(
        strategy="median",
        add_indicator=True
    )),
    ("forest", RandomForestRegressor(
        n_estimators=300,
        min_samples_leaf=3,
        random_state=42,
        n_jobs=-1
    ))
])

cv = KFold(
    n_splits=5,
    shuffle=True,
    random_state=42
)

y_log = np.log1p(y)

pred_log = cross_val_predict(
    model,
    X,
    y_log,
    cv=cv
)

pred = np.maximum(np.expm1(pred_log), 0)

print("전체 지역:", len(data))
print("사용한 기본 설명변수:", len(X.columns))
print("교차검증 R2 (로그 척도):", round(r2_score(y_log, pred_log), 4))
print("교차검증 MAE (관광객 수):", round(mean_absolute_error(y, pred), 2))

results = data[
    ["region_code", "region", target]
].copy()

results["predicted_tourist_count"] = pred
results["actual_minus_predicted"] = y - pred
results["log_gap"] = y_log - pred_log

results = results.sort_values("log_gap")

OUTPUT.mkdir(parents=True, exist_ok=True)

results.to_csv(
    OUTPUT / "model_predictions_2025.csv",
    index=False,
    encoding="utf-8-sig"
)

model.fit(X, y_log)

imputer = model.named_steps["imputer"]
forest = model.named_steps["forest"]

feature_names = imputer.get_feature_names_out(X.columns)

importance = pd.DataFrame({
    "feature": feature_names,
    "importance": forest.feature_importances_
}).sort_values("importance", ascending=False)

importance.to_csv(
    OUTPUT / "feature_importance.csv",
    index=False,
    encoding="utf-8-sig"
)

print("\n중요 변수 상위 10개:")
print(importance.head(10).to_string(index=False))

print("\n예측 대비 실제 방문객이 적은 지역 상위 10개:")
print(
    results[
        ["region_code", "region", target,
         "predicted_tourist_count", "log_gap"]
    ].head(10).to_string(index=False)
)

print("\n모델 학습 및 결과 저장 완료")
