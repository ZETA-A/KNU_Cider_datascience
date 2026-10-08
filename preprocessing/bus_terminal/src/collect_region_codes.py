from pathlib import Path

from collect.download_region_codes import download_region_codes
from collect.collect_region_dates import collect_region_dates
from preprocess.build_region_reference import build_region_reference
from preprocess.save_data import save_data

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DATA_DIR = BASE_DIR / "data" / "raw"
REGION_DATE_FILE = RAW_DATA_DIR / "region_code_dates.csv"
REGION_FILE = RAW_DATA_DIR / "region_codes.csv"
URL = "https://www.code.go.kr/etc/codeFullDown.do"
REGION_REFERENCE_DATE = "20251231"


def main():
    download_region_codes(URL, RAW_DATA_DIR)
    collect_region_dates(RAW_DATA_DIR)

    reference = build_region_reference(REGION_DATE_FILE, REGION_REFERENCE_DATE)
    save_data(reference, REGION_FILE)


if __name__ == "__main__":
    main()
