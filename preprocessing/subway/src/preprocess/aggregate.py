import pandas as pd


def aggregate_subway(df: pd.DataFrame, reference: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["station_base"] = df["station"].str.replace(r"\(.*?\)", "", regex=True).str.strip()

    stations = df.drop_duplicates(["region_code", "station_base"])
    counts = stations.groupby("region_code").size()

    result = reference[["region_code", "region"]].copy()
    result["subway_station_count"] = (
        result["region_code"].map(counts).fillna(0).astype(int)
    )

    total = result["subway_station_count"].sum()
    served = (result["subway_station_count"] > 0).sum()
    print(f"[CHECK] 고유 지하철역 {total}개 | 보유 시군구 {served}개")
    return result.sort_values("region_code")
