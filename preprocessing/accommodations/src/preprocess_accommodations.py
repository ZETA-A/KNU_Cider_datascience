from pathlib import Path
import unicodedata

from preprocess.load_data import load_data
from preprocess.clean_data import clean_data
from preprocess.match_regions import build_reference, match_regions
from preprocess.aggregate import aggregate_annual
from preprocess.validate_data import validate_data
from preprocess.save_data import save_data, save_metadata

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
CODE_DIR = BASE_DIR.parent / "region_code" / "data" / "raw"
RAW_FILE = RAW_DIR / "문화_숙박업.csv"
ANNUAL_FILE = BASE_DIR / "data" / "processed" / "accommodation_annual_2023_2025.csv"
START_YEAR = 2023
END_YEAR = 2025
REGION_REFERENCE_DATE = "20251231"


def main():
    df = load_data(RAW_FILE)
    df = clean_data(df)
    reference, code_parents = build_reference(CODE_DIR / "region_code_dates.csv", REGION_REFERENCE_DATE)
    df = match_regions(df, reference, code_parents, CODE_DIR / "legal_region_codes.txt")
    save_data(df.loc[df["region_code"].eq("")], RAW_DIR / "unmatched_regions.csv")
    if df["region_code"].eq("").any():
        raise ValueError("지역 연결을 검토하세요. 미확인 항목을 0건으로 처리하지 않습니다.")
    annual = aggregate_annual(df, reference, START_YEAR, END_YEAR)
    validate_data(df, annual, reference, START_YEAR, END_YEAR)
    save_data(reference, RAW_DIR / "region_reference_2025.csv")
    save_data(df.loc[df["date_issue"].ne("")], RAW_DIR / "date_issues.csv")
    save_data(df, RAW_DIR / "accommodation_region_matches.csv")
    save_data(annual, ANNUAL_FILE)
    source_file = next(p for p in RAW_DIR.glob("*.csv") if unicodedata.normalize("NFC",p.name) == RAW_FILE.name)
    save_metadata(RAW_DIR, source_file, REGION_REFERENCE_DATE)
    print("전처리 완료: 인허가·폐업 기록 기준 연말 업소 수 추정치")


if __name__ == "__main__":
    main()
