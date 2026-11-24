
from pathlib import Path
import pandas as pd

BASE = Path("preprocessing/result")
OUTPUT = Path("model/daehun/data/model_dataset_2025.csv")


def load_csv(filename):
    return pd.read_csv(
        BASE / filename,
        dtype={"region_code": str},
        encoding="utf-8-sig"
    )


data = load_csv("visitor_annual_2023_2025.csv")
data = data.loc[
    data["year"] == 2025,
    ["year", "region_code", "region", "total_tourist_count"]
].copy()

if len(data) != 229 or data["region_code"].duplicated().any():
    raise ValueError("관광객 기준 데이터의 지역 수 또는 코드가 올바르지 않습니다.")

sources = [
    (
        "tourism_resource_counts.csv", None,
        ["total_resource_count", "nature_count", "culture_count",
         "history_count", "leisure_count", "shopping_count"]
    ),
    (
        "population_annual_2023_2025.csv", 2025,
        ["population"]
    ),
    (
        "seoul_driving_time_ors.csv", None,
        ["driving_minutes", "driving_km", "status"]
    ),
    (
        "accommodation_annual_2023_2025.csv", 2025,
        ["accommodation_count"]
    ),
    (
        "restaurants_annual_2023_2025.csv", 2025,
        ["restaurant_count_estimate"]
    ),
    (
        "cultural_heritage_annual_2023_2025.csv", 2025,
        ["known_active_designations"]
    ),
    (
        "cultural_facilities_annual_2023_2025.csv", 2025,
        ["cultural_facility_count"]
    ),
    (
        "festival_annual_2023_2025.csv", 2025,
        ["planned_festival_count"]
    ),
    (
        "public_transit_from_seoul.csv", None,
        ["public_transit_minutes_from_seoul"]
    ),
    (
        "highway_ic_accessibility.csv", None,
        ["ic_count", "nearest_ic_km"]
    ),
    (
        "land_size.csv", None,
        ["area_km2"]
    ),
    (
        "bus_terminal.csv", None,
        ["bus_terminal_count"]
    ),
    (
        "coastal.csv", None,
        ["is_coastal"]
    ),
    (
        "seoul_bound_buses.csv", None,
        ["seoul_bound_bus_count"]
    ),
    (
        "subway.csv", None,
        ["subway_station_count"]
    ),
    (
        "business_establishments_annual_2023_2024.csv", 2024,
        ["business_establishment_count"]
    ),
    (
        "weather_annual_2023_2025.csv", 2025,
        ["mean_temperature_c", "annual_precipitation_mm_estimate"]
    )
]

for filename, year, columns in sources:
    source = load_csv(filename)


    if filename == "tourism_resource_counts.csv":
        reference = load_csv("visitor_annual_2023_2025.csv")
        reference = reference.loc[
            (reference["year"] == 2025)
            & reference["region_code"].str.startswith(("29", "46")),
            ["region", "region_code"]
        ]

        if len(reference) != 27 or reference["region"].duplicated().any():
            raise ValueError("광주·전남 지역코드 기준 확인 필요")

        code_map = reference.set_index("region")["region_code"]
        mask = source["region_code"].str.startswith("12")

        if mask.sum() != 27 or not source.loc[mask, "region"].isin(code_map.index).all():
            raise ValueError("관광자원 지역명 대응 확인 필요")

        source.loc[mask, "region_code"] = (
            source.loc[mask, "region"].map(code_map)
        )


    if year is not None:
        source = source.loc[source["year"] == year].copy()

    selected = source[["region_code"] + columns].copy()

    if selected["region_code"].duplicated().any():
        raise ValueError(f"{filename}: 지역코드 중복")

    for col in columns:
        if col != "status":
            selected[col] = pd.to_numeric(
                selected[col], errors="coerce"
            )

    data = data.merge(
        selected,
        on="region_code",
        how="left",
        validate="one_to_one"
    )

    print(filename, "병합 완료")


stations = load_csv("station_classification.csv")

station_counts = (
    stations.groupby("region_code")["역이름"]
    .nunique()
    .reset_index(name="listed_rail_station_count")
)

data = data.merge(
    station_counts,
    on="region_code",
    how="left",
    validate="one_to_one"
)

data["listed_rail_station_count"] = (
    data["listed_rail_station_count"].fillna(0).astype(int)
)

data["not_drivable"] = (
    data["status"] == "not_drivable"
).astype(int)

data = data.rename(columns={"status": "driving_status"})

if len(data) != 229 or data["region_code"].duplicated().any():
    raise ValueError("통합 데이터의 지역 수 또는 코드가 올바르지 않습니다.")

OUTPUT.parent.mkdir(parents=True, exist_ok=True)

data = data.sort_values("region_code")
data.to_csv(OUTPUT, index=False, encoding="utf-8-sig")

print("\n통합 완료")
print("전체 지역:", len(data))
print("전체 컬럼:", len(data.columns))
print("지역코드 중복:", data["region_code"].duplicated().sum())

print("\n결측값이 있는 컬럼:")
missing = data.isna().sum()
print(missing[missing > 0].sort_values(ascending=False))

print("\n저장 경로:", OUTPUT)
