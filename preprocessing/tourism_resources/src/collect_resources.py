import os
from pathlib import Path

from dotenv import load_dotenv

from collect.collect_all import collect_all
from collect.save_raw_data import save_raw_data

BASE_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BASE_DIR.parent / ".env"
RAW_DATA_DIR = BASE_DIR / "data" / "raw"
RAW_FILE = RAW_DATA_DIR / "tourism_resource_raw.csv"

URL = "https://apis.data.go.kr/B551011/KorService2"
NUM_OF_ROWS = 1000


def main():
    load_dotenv(ENV_PATH)
    service_key = os.getenv("API_KEY") or os.getenv("TOUR_API_KEY")

    if not service_key:
        raise ValueError(".env에 API_KEY 또는 TOUR_API_KEY가 설정되어 있지 않습니다.")

    RAW_DATA_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    snapshot = collect_all(
        RAW_DATA_DIR,
        service_key,
        URL,
        NUM_OF_ROWS,
    )

    save_raw_data(snapshot, RAW_FILE)

    print()
    print("수집 완료")


if __name__ == "__main__":
    main()
