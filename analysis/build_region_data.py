import argparse
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
KEY = "region_code"
YEAR_KEY = [KEY, "year"]
IDENTITY = [KEY, "province", "region"]
YEARS = [2023, 2024, 2025]
ANNUAL = {
    "visitor_annual_2023_2025.csv": {},
    "population_annual_2023_2025.csv": {},
    "accommodation_annual_2023_2025.csv": {},
    "restaurants_annual_2023_2025.csv": {"growth_rate_pct": "restaurant_growth_rate_pct"},
    "business_establishments_annual_2023_2024.csv": {},
    "cultural_facilities_annual_2023_2025.csv": {},
    "cultural_heritage_annual_2023_2025.csv": {
        "collection_date": "heritage_collection_date",
        "estimate_status": "heritage_estimate_status",
        "is_estimate": "heritage_is_estimate",
    },
    "festival_annual_2023_2025.csv": {},
    "weather_annual_2023_2025.csv": {},
}
SNAPSHOTS = {
    "coastal.csv": {"reference_date": "coastal_reference_date"},
    "land_size.csv": {},
    "tourism_resource_counts.csv": {"collected_at": "tourism_resources_collected_at"},
    "bus_terminal.csv": {},
    "highway_ic_accessibility.csv": {},
    "subway.csv": {},
    "public_transit_from_seoul.csv": {
        "collection_status": "public_transit_status",
        "collected_at": "public_transit_collected_at",
    },
    "seoul_driving_time_ors.csv": {
        "status": "driving_status",
        "collected_at": "driving_collected_at",
    },
    "seoul_bound_buses.csv": {
        "reference_date": "seoul_bus_reference_date",
        "collection_status": "seoul_bus_status",
    },
}


def read_csv(path):
    return pd.read_csv(path, encoding="utf-8-sig", dtype={KEY: "string"})


def require_unique(frame, keys, name):
    if frame[keys].isna().any().any() or frame.duplicated(keys).any():
        raise ValueError(f"{name}: 연결 키가 비어 있거나 중복됩니다.")


def join_region_data(base, data, keys, name, allow_unmatched=False):
    require_unique(data, keys, name)
    missing = data.loc[~data[KEY].isin(base[KEY]), [KEY, "region"]]
    if not missing.empty:
        if not allow_unmatched:
            raise ValueError(f"{name}: 기준표에 없는 지역코드 {missing[KEY].tolist()}")
        print(f"[미연결] {name} {len(missing)}행")
        print(missing.to_string(index=False))

    values = data.drop(columns=["region", "province"], errors="ignore")
    overlap = (set(base) & set(values)) - set(keys)
    if overlap:
        raise ValueError(f"{name}: 중복 열 {sorted(overlap)}")
    return base.merge(values, on=keys, how="left", validate="one_to_one")


def build_annual(source, regions):
    panel = regions[IDENTITY].merge(pd.DataFrame({"year": YEARS}), how="cross")
    for name, aliases in ANNUAL.items():
        data = read_csv(source / name).rename(columns=aliases)
        if not data["year"].isin(YEARS).all():
            raise ValueError(f"{name}: 지원 기간 밖의 연도가 있습니다.")
        panel = join_region_data(panel, data, YEAR_KEY, name)
    return panel.sort_values(["year", KEY])


def growth_rate(panel, column):
    by_year = panel.pivot(index=KEY, columns="year", values=column)
    start, end = by_year[YEARS[0]], by_year[YEARS[-1]]
    return end.div(start.where(start.gt(0))).sub(1).mul(100)


def add_province_rail(features, source):
    rail = read_csv(source / "station_classification.csv")
    flags = rail["KTX/SRT"].astype(str).str.strip().str.lower()
    unknown = ~flags.isin(["true", "false"])
    if unknown.any():
        raise ValueError("철도역 분류에 확인되지 않은 값이 있습니다.")
    unmatched = sorted(set(rail["지역"]) - set(features["province"]))
    if unmatched:
        raise ValueError(f"철도역 분류에 연결되지 않은 시도가 있습니다. {unmatched}")
    counts = rail.assign(
        province_ktx_srt_station_count=flags.eq("true"),
        province_regular_rail_station_count=flags.eq("false"),
    ).groupby("지역")[["province_ktx_srt_station_count", "province_regular_rail_station_count"]].sum()
    return features.join(counts, on="province", validate="many_to_one")


def build_features(source, panel):
    features = panel.loc[panel["year"].eq(YEARS[-1])].set_index(KEY).copy()
    features = features.rename(columns={"year": "annual_reference_year"})
    business = read_csv(source / "business_establishments_annual_2023_2024.csv")
    business_columns = [c for c in business if c.endswith("_count")]
    business_year = business["year"].max()
    latest_business = panel.loc[panel["year"].eq(business_year)].set_index(KEY)
    features[business_columns] = latest_business[business_columns]
    features["business_reference_year"] = business_year

    total = features["business_establishment_count"]
    for column in business_columns:
        if column != "business_establishment_count":
            features[column.removesuffix("_count") + "_share"] = features[column].div(
                total.where(total.gt(0))
            )

    visitors = features["total_tourist_count"]
    for column in ["accommodation_count", "restaurant_count_estimate"]:
        features[column + "_per_10000_tourists"] = features[column].div(
            visitors.where(visitors.gt(0))
        ).mul(10000)

    features["mean_annual_tourists_2023_2025"] = panel.groupby(KEY)["total_tourist_count"].mean()
    for column in ["total_tourist_count", "accommodation_count", "restaurant_count_estimate"]:
        features[column + "_change_pct_2023_2025"] = growth_rate(panel, column)

    features = features.reset_index()
    for name, aliases in SNAPSHOTS.items():
        data = read_csv(source / name).rename(columns=aliases)
        features = join_region_data(
            features, data, [KEY], name,
            allow_unmatched=name == "tourism_resource_counts.csv",
        )
    features["land_size_reference_month"] = "2025-12"
    features["subway_reference_date"] = "2026-06-30"
    return add_province_rail(features, source).sort_values(KEY)


def main():
    parser = argparse.ArgumentParser(description="시군구별 분석용 CSV 생성")
    parser.add_argument("--source", type=Path, default=ROOT / "preprocessing" / "result")
    parser.add_argument("--output", type=Path, default=ROOT / "analysis" / "data")
    args = parser.parse_args()

    regions = read_csv(args.source / "region_codes.csv")
    require_unique(regions, [KEY], "region_codes.csv")
    panel = build_annual(args.source, regions)
    features = build_features(args.source, panel)
    if len(panel) != len(regions) * len(YEARS) or len(features) != len(regions):
        raise ValueError("통합 후 행 수가 기준표와 일치하지 않습니다.")

    args.output.mkdir(parents=True, exist_ok=True)
    for name, frame in [("region_year.csv", panel), ("region_features.csv", features)]:
        frame.to_csv(args.output / name, index=False, encoding="utf-8-sig")
        print(f"[저장] {args.output / name} ({len(frame)}행)")


if __name__ == "__main__":
    main()
