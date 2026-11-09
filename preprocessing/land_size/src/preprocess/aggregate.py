import pandas as pd


def aggregate_land(df: pd.DataFrame, reference: pd.DataFrame) -> pd.DataFrame:
    area = df.groupby("region_code", as_index=False)["area_m2"].sum()

    result = reference[["region_code", "region"]].merge(area, on="region_code", how="left")
    missing = result.loc[result["area_m2"].isna(), "region"].tolist()
    if missing:
        raise ValueError(f"면적 누락 지역: {missing}")

    result["area_km2"] = (result["area_m2"] / 1_000_000).round(3)

    print(f"[CHECK] 면적 집계 지역 수: {len(result)}")
    return result[["region_code", "region", "area_km2"]].sort_values("region_code")
