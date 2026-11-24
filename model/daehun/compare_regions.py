
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler

BASE = Path("model/daehun/data")

data = pd.read_csv(
    BASE / "model_dataset_2025.csv",
    dtype={"region_code": str},
    encoding="utf-8-sig"
)

predictions = pd.read_csv(
    BASE / "model_predictions_2025.csv",
    dtype={"region_code": str},
    encoding="utf-8-sig"
)

data = data.merge(
    predictions[["region_code", "predicted_tourist_count"]],
    on="region_code",
    validate="one_to_one"
)


island_regions = ["울릉군", "옹진군", "제주시", "서귀포시"]

island_mask = data["region"].isin(island_regions)

island_access_columns = [
    "driving_minutes",
    "nearest_ic_km",
    "ic_count",
    "bus_terminal_count"
]

data.loc[island_mask, island_access_columns] = np.nan


if len(data) != 229 or data["region_code"].duplicated().any():
    raise ValueError("지역 수 또는 지역코드가 올바르지 않습니다.")

data["region_type"] = data["region"].str[-1]

data["actual_pred_ratio"] = (
    data["total_tourist_count"]
    / data["predicted_tourist_count"]
)

data["accommodation_per_10k"] = (
    data["accommodation_count"] / data["population"] * 10000
)

data["restaurants_per_10k"] = (
    data["restaurant_count_estimate"] / data["population"] * 10000
)

data["cultural_facilities_per_10k"] = (
    data["cultural_facility_count"] / data["population"] * 10000
)

metrics = [
    ("accommodation_per_10k", "인구 1만 명당 숙박시설", "low"),
    ("restaurants_per_10k", "인구 1만 명당 음식점", "low"),
    ("cultural_facilities_per_10k", "인구 1만 명당 문화시설", "low"),
    ("planned_festival_count", "축제 계획 수", "low"),
    ("bus_terminal_count", "버스터미널 수", "low"),
    ("ic_count", "고속도로 IC 수", "low"),
    ("driving_minutes", "서울 자동차 이동시간", "high"),
    ("nearest_ic_km", "최근접 IC 직선거리", "high")
]

results = []
peer_results = []

for region_type, group in data.groupby("region_type"):
    valid = group.dropna(
        subset=["population", "total_resource_count"]
    ).copy()

    valid = valid[valid["population"] > 0].reset_index(drop=True)

    if len(valid) < 6:
        continue

    match_values = np.log1p(
        valid[["population", "total_resource_count"]].clip(lower=0)
    )

    scaled = StandardScaler().fit_transform(match_values)

    for i in range(len(valid)):
        target = valid.iloc[i]

        distances = np.sqrt(
            ((scaled - scaled[i]) ** 2).sum(axis=1)
        )

        distances[i] = np.inf

        peer_indices = np.argsort(distances)[:5]
        peers = valid.iloc[peer_indices]

        weaknesses = []

        for column, label, direction in metrics:
            value = target[column]
            peer_median = peers[column].median()

            if pd.isna(value) or pd.isna(peer_median):
                continue

            if peer_median <= 0:
                continue

            if direction == "low":
                is_weak = value < peer_median * 0.8
            else:
                is_weak = value > peer_median * 1.2

            if is_weak:
                weaknesses.append(
                    f"{label}: {value:.1f} "
                    f"(비교지역 중앙값 {peer_median:.1f})"
                )

        peer_names = [
            f"{row['region']}({row['region_code']})"
            for _, row in peers.iterrows()
        ]

        results.append({
            "region_code": target["region_code"],
            "region": target["region"],
            "region_type": region_type,
            "actual_tourists": target["total_tourist_count"],
            "predicted_tourists": target["predicted_tourist_count"],
            "actual_pred_ratio": target["actual_pred_ratio"],
            "population": target["population"],
            "total_resource_count": target["total_resource_count"],
            "similar_regions": ", ".join(peer_names),
            "weakness_count": len(weaknesses),
            "weakness_candidates": "; ".join(weaknesses)
        })

        for rank, (index, peer) in enumerate(
            peers.iterrows(), start=1
        ):
            peer_results.append({
                "region_code": target["region_code"],
                "region": target["region"],
                "peer_rank": rank,
                "peer_region_code": peer["region_code"],
                "peer_region": peer["region"],
                "similarity_distance": distances[peer_indices[rank - 1]],
                "peer_actual_tourists": peer["total_tourist_count"],
                "peer_population": peer["population"],
                "peer_resource_count": peer["total_resource_count"],
                "peer_accommodation_count": peer["accommodation_count"],
                "peer_restaurant_count": peer["restaurant_count_estimate"],
                "peer_driving_minutes": peer["driving_minutes"]
            })

result = pd.DataFrame(results)

result = result.sort_values(
    "actual_pred_ratio",
    ascending=True
)

peer_result = pd.DataFrame(peer_results)

BASE.mkdir(parents=True, exist_ok=True)

result.to_csv(
    BASE / "region_weakness_2025.csv",
    index=False,
    encoding="utf-8-sig"
)

peer_result.to_csv(
    BASE / "peer_comparison_2025.csv",
    index=False,
    encoding="utf-8-sig"
)

print("전체 지역:", len(data))
print("유사 지역 비교 완료:", len(result))
print("비교 불가능 지역:", len(data) - len(result))

print("\n예측 대비 방문객이 적은 지역 상위 10개")

for _, row in result.head(10).iterrows():
    print(f"\n지역: {row['region']} ({row['region_code']})")
    print(f"실제/예측 비율: {row['actual_pred_ratio']:.2f}")
    print(f"비교 지역: {row['similar_regions']}")
    print(f"상대적 약점 후보 수: {row['weakness_count']}")

    if row["weakness_candidates"]:
        for weakness in row["weakness_candidates"].split("; "):
            print(" -", weakness)
    else:
        print(" - 설정한 기준에서 확인된 약점 후보 없음")

print("\n저장 완료")
print(BASE / "region_weakness_2025.csv")
print(BASE / "peer_comparison_2025.csv")
