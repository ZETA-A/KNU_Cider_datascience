from pathlib import Path

import pandas as pd

from preprocess.station_addresses import add_station_addresses
from preprocess.map_regions import map_regions
from preprocess.select_columns import select_columns

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_PATH = BASE_DIR / "data" / "raw" / "station_rail_raw.csv"
PROCESS_DIR = BASE_DIR / "data" / "processed"
OUT_PATH = PROCESS_DIR / "station_classification.csv"


def main():
    if not RAW_PATH.exists():
        raise FileNotFoundError(f"원본 파일이 없습니다: {RAW_PATH}")
    PROCESS_DIR.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(RAW_PATH, dtype=str).fillna("")

    df = map_regions(add_station_addresses(df, BASE_DIR / "data" / "raw" / "station_addresses.csv"))

    out = select_columns(df)

    out.to_csv(OUT_PATH, index=False, encoding="utf-8-sig", lineterminator="\n")

    print(f"전체 {len(out)}개 / 출력 열 {len(out.columns)}개")
    print(f"저장: {OUT_PATH}")


if __name__ == "__main__":
    main()