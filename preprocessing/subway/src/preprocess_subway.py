import sys
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR.parents[1]))

from preprocess.load_subway import load_subway
from preprocess.map_regions import map_regions
from preprocess.aggregate import aggregate_subway
from preprocess.save_data import save_data

RAW_DIR = BASE_DIR / "data" / "raw"
CODE_DIR = BASE_DIR.parent / "region_code" / "data" / "processed"
OUT_FILE = BASE_DIR / "data" / "processed" / "subway.csv"


def main():
    raw_path = next(RAW_DIR.glob("*도시철도역사*.xlsx"))
    reference = pd.read_csv(CODE_DIR / "region_codes.csv", dtype=str)

    df = load_subway(raw_path)
    df = map_regions(df, CODE_DIR / "region_crosswalk.csv")
    result = aggregate_subway(df, reference)

    save_data(result, OUT_FILE)
    print("\n전처리 완료")


if __name__ == "__main__":
    main()
