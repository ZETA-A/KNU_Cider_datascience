from pathlib import Path

import pandas as pd


def count_terminals(path: Path, regions) -> pd.DataFrame:
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    df = df.loc[df["region_code"].ne("") & df["place_name"].str.contains("터미널")]

    counts = df.groupby("region_code")["id"].nunique()
    result = pd.DataFrame(regions, columns=["region_code", "region"])
    result["bus_terminal_count"] = (
        result["region_code"].map(counts).fillna(0).astype(int)
    )

    print(f"[FILTER] 터미널 수: {result['bus_terminal_count'].sum()}개")
    return result
