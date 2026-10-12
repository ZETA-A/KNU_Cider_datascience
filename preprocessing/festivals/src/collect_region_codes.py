from pathlib import Path

from collect.download_region_codes import download_region_codes
from collect.collect_region_dates import collect_region_dates

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DATA_DIR = BASE_DIR / "data" / "raw"
URL = "https://www.code.go.kr/etc/codeFullDown.do"


def main():
    download_region_codes(URL, RAW_DATA_DIR)
    collect_region_dates(RAW_DATA_DIR)


if __name__ == "__main__":
    main()
