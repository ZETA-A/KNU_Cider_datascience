from pathlib import Path

import pandas as pd


def load_subway(path: Path) -> pd.DataFrame:
    df = pd.read_excel(path, sheet_name=0, dtype=str)

    required = ["역사명", "노선명", "운영기관명", "역사도로명주소"]
    if not set(required).issubset(df.columns):
        raise ValueError("필수 컬럼이 없습니다.")

    result = df[required].rename(columns={
        "역사명": "station",
        "노선명": "line",
        "운영기관명": "operator",
        "역사도로명주소": "address",
    })
    result["address"] = result["address"].fillna("").str.strip()

    print(f"[LOAD] 역·노선 행: {len(result)}")
    return result
