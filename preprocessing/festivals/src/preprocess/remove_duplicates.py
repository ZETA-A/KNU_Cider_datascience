import pandas as pd


def remove_duplicates(df: pd.DataFrame):
    keys = [
        "year", "source_province", "source_region", "festival_name", "venue", "period_text",
    ]
    mask = df.duplicated(keys, keep="first")
    print(f"[FILTER] 동일 원본 항목 중복 제거: {mask.sum()}건")
    return df.loc[~mask].copy(), df.loc[mask].copy()
