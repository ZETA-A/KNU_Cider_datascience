import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

from collect.fetch_kakao_terminals import fetch_kakao_terminals
from collect.kakao_client import CachedKakao
from preprocess.save_data import save_data

BASE_DIR = Path(__file__).resolve().parent.parent
REPO_DIR = Path(__file__).resolve().parents[3]
ENV_PATH = BASE_DIR.parent / ".env"
RAW_DATA_DIR = BASE_DIR / "data" / "raw"
INTERIM_DIR = BASE_DIR / "data" / "interim"
REGION_FILE = REPO_DIR / "preprocessing" / "region_code" / "data" / "processed" / "region_codes.csv"
RAW_FILE = RAW_DATA_DIR / "kakao_terminals_raw.csv"


def main():
    load_dotenv(ENV_PATH)
    kakao_key = os.getenv("KAKAO_REST_API")

    if not kakao_key:
        raise ValueError(".env에 KAKAO_REST_API가 설정되어 있지 않습니다.")

    RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)
    region_names = pd.read_csv(REGION_FILE, dtype=str)["region"].tolist()
    kakao = CachedKakao(kakao_key, INTERIM_DIR / "kakao_terminal_cache.json")

    terminals = fetch_kakao_terminals(kakao, region_names)
    save_data(pd.DataFrame(terminals), RAW_FILE)

    print()
    print("수집 완료")


if __name__ == "__main__":
    main()
