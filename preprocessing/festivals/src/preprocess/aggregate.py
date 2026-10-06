import pandas as pd


def aggregate_annual(df: pd.DataFrame) -> pd.DataFrame:
    selected = df.loc[df["region_code"].ne("")].copy()
    selected["planned_festival_count"] = 1
    return (
        selected.groupby(["year", "region_code", "region"], as_index=False)["planned_festival_count"]
        .sum()
        .sort_values(["year", "region_code"])
        .reset_index(drop=True)
    )
