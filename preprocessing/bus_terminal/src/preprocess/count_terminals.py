from pathlib import Path

import pandas as pd

from preprocessing.region_code.src.region_lookup import link_regions

REGION_FILE = (
    Path(__file__).resolve().parents[4]
    / "preprocessing" / "region_code" / "data" / "processed" / "region_codes.csv"
)
GWANGJU_GU = {"동구", "서구", "남구", "북구", "광산구"}


def normalize_region(sido: str, sigungu: str):
    if sido == "전남광주통합특별시":
        sido = "광주광역시" if sigungu in GWANGJU_GU else "전라남도"
    tokens = sigungu.split()
    if len(tokens) == 2 and tokens[1].endswith("구"):
        sigungu = tokens[0]
    return sido, sigungu


def count_terminals(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    normalized = [
        normalize_region(sido, sigungu)
        for sido, sigungu in zip(df["kakao_sido"], df["kakao_sigungu"])
    ]
    df["kakao_sido"] = [sido for sido, _ in normalized]
    df["kakao_sigungu"] = [sigungu for _, sigungu in normalized]

    df = link_regions(df, "kakao_sido", "kakao_sigungu", require_complete=False)
    print(f"[CHECK] 지역코드 미확인: {df['region_code'].isna().sum()}건")

    terminals = df.loc[df["region_code"].notna() & df["place_name"].str.contains("터미널")]
    counts = terminals.groupby("region_code")["id"].nunique()

    result = pd.read_csv(REGION_FILE, dtype=str)[["region_code", "region"]]
    result["bus_terminal_count"] = (
        result["region_code"].map(counts).fillna(0).astype(int)
    )

    print(f"[FILTER] 터미널 수: {result['bus_terminal_count'].sum()}개")
    return result
