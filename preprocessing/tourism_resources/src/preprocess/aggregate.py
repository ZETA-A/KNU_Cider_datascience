import pandas as pd

from preprocess.classify_resources import TYPES


def aggregate_resources(df: pd.DataFrame, regions: pd.DataFrame, collected_at: str) -> pd.DataFrame:
    counts = (
        df.loc[df["analysis_type"].isin(TYPES)]
        .groupby(["region_code", "analysis_type"])["contentid"]
        .nunique()
        .unstack(fill_value=0)
        .reindex(columns=TYPES, fill_value=0)
    )
    result = regions.merge(counts, left_on="region_code", right_index=True, how="left")
    result[TYPES] = result[TYPES].fillna(0).astype(int)
    result = result.rename(columns={kind: f"{kind}_count" for kind in TYPES})
    count_columns = [f"{kind}_count" for kind in TYPES]
    result["total_resource_count"] = result[count_columns].sum(axis=1)
    result["collected_at"] = collected_at
    result["definition"] = "수집일 기준 TourAPI 등록 관광자원 수"

    if result["total_resource_count"].sum() != df["analysis_type"].isin(TYPES).sum():
        raise ValueError("총수와 유형별 합계 보존 검증에 실패했습니다.")

    return result[[
        "region_code", "region", "total_resource_count",
        *count_columns, "collected_at", "definition",
    ]].sort_values("region_code")
