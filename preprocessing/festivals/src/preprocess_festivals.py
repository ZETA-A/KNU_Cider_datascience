from pathlib import Path

from preprocess.load_data import load_data
from preprocess.clean_data import clean_data
from preprocess.match_regions import match_regions
from preprocess.remove_duplicates import remove_duplicates
from preprocess.aggregate import aggregate_annual
from preprocess.validate_data import validate_data
from preprocess.save_data import save_data, save_reports
from preprocess.build_region_reference import build_region_reference

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DATA_DIR = BASE_DIR / "data" / "raw"
CODE_DIR = BASE_DIR.parent / "region_code" / "data" / "raw"
REGION_DATE_FILE = CODE_DIR / "region_code_dates.csv"
REGION_REFERENCE_FILE = RAW_DATA_DIR / "region_reference_2025.csv"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
ANNUAL_FILE = PROCESSED_DIR / "festival_annual_2023_2025.csv"
START_YEAR = 2023
END_YEAR = 2025
REGION_REFERENCE_DATE = "20251231"


def main():
    df = load_data(RAW_DATA_DIR, START_YEAR, END_YEAR)
    df = clean_data(df)
    region_reference = build_region_reference(REGION_DATE_FILE, REGION_REFERENCE_DATE)
    df = match_regions(df, region_reference)
    df, duplicates = remove_duplicates(df)
    annual_df = aggregate_annual(df)
    validate_data(df, annual_df, region_reference)
    save_data(region_reference, REGION_REFERENCE_FILE)
    save_reports(df, duplicates, RAW_DATA_DIR)
    save_data(annual_df, ANNUAL_FILE)

    print()
    print("전처리 완료: 연간 개최 예정 축제 수")


if __name__ == "__main__":
    main()
