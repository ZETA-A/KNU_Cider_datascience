from pathlib import Path

from collect.collect_all import collect_all

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DATA_DIR = BASE_DIR / "data" / "raw"
DOWNLOAD_URL = "https://www.code.go.kr/etc/codeFullDown.do"
LOOKUP_URL = "https://www.code.go.kr/stdcode/regCodeL.do"
MAX_WORKERS = 4


def main():
    collect_all(RAW_DATA_DIR, DOWNLOAD_URL, LOOKUP_URL, MAX_WORKERS)


if __name__ == "__main__":
    main()
