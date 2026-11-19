from pathlib import Path

import pandas as pd

from preprocessing.region_code.src.region_lookup import find_region, load_region_lookup


def map_regions(df: pd.DataFrame, crosswalk_file: Path) -> pd.DataFrame:
    lookup = load_region_lookup(crosswalk_file)

    records = []
    for row in df.to_dict("records"):
        result = find_region(row["source_province"], row["source_region"], lookup)
        if result is None:
            raise ValueError(
                f"지역 코드 미연결: {row['source_province']} {row['source_region']}"
            )
        records.append({**row, **result})

    print(f"[CHECK] 지역 연결 {len(records)}행")
    return pd.DataFrame(records)
