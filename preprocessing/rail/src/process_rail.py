from pathlib import Path

import pandas as pd

from preprocess.station_addresses import add_station_addresses
from preprocess.map_regions import map_regions

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_PATH = BASE_DIR / "data" / "raw" / "station_rail_raw.csv"
PROCESS_DIR = BASE_DIR / "data" / "processed"
OUT_PATH = PROCESS_DIR / "station_classification.csv"

COLS = ["region_code", "province", "region", "region_reference_date", "region_mapping_method", "지역", "시군구", "역이름", "KTX/SRT", "소요시간", "주소", "지번주소", "주소시도", "역분류", "주소출처", "보조출처", "주소확인일", "확인방법", "주소비고"]


def main():
    if not RAW_PATH.exists():
        raise FileNotFoundError(f"원본 파일이 없습니다: {RAW_PATH}")
    PROCESS_DIR.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(RAW_PATH, dtype=str).fillna("")

    df = map_regions(add_station_addresses(df, BASE_DIR / "data" / "raw" / "station_addresses.csv"))

    ktx = df[df["KTX/SRT"] == "True"]
    normal = df[df["KTX/SRT"] == "False"]
    out = pd.concat([ktx, normal])[COLS]

    out.to_csv(OUT_PATH, index=False, encoding="utf-8-sig", lineterminator="\n")

    print(f"전체 {len(df)}개 / KTX/SRT {len(ktx)}개 / 일반철도 {len(normal)}개")
    print(f"저장: {OUT_PATH}")


if __name__ == "__main__":
    main()