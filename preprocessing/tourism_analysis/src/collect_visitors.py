import os
from pathlib import Path

from dotenv import load_dotenv

from collect.collect_all import collect_all
from collect.merge_monthly_files import merge_monthly_files

BASE_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BASE_DIR.parent / ".env"
RAW_DATA_DIR = BASE_DIR / "data" / "raw"
MONTHLY_DATA_DIR = RAW_DATA_DIR / "monthly"
RAW_FILE = RAW_DATA_DIR / "visitor_raw_2023_2025.csv"

URL = (
    "https://apis.data.go.kr/"
    "B551011/DataLabService/locgoRegnVisitrDDList"
)
NUM_OF_ROWS = 5000
START_YEAR = 2023
END_YEAR = 2025


def main():
    load_dotenv(ENV_PATH)
    service_key = os.getenv("TOUR_API_KEY")

    if not service_key:
        raise ValueError(
            ".env에 TOUR_API_KEY가 설정되어 있지 않습니다."
        )

    MONTHLY_DATA_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    collect_all(
        START_YEAR,
        END_YEAR,
        MONTHLY_DATA_DIR,
        service_key,
        URL,
        NUM_OF_ROWS,
    )

    merge_monthly_files(
        MONTHLY_DATA_DIR,
        RAW_FILE,
    )


if __name__ == "__main__":
    main()
