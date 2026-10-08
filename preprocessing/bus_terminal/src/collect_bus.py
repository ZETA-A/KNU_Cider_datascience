import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

from collect.fetch_kakao_terminals import fetch_kakao_terminals
from collect.kakao_client import CachedKakao
from preprocess.regions import load_regions
from preprocess.save_data import save_data

BASE_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BASE_DIR / ".env"
RAW_DATA_DIR = BASE_DIR / "data" / "raw"
INTERIM_DIR = BASE_DIR / "data" / "interim"
REGION_FILE = RAW_DATA_DIR / "region_codes.csv"
RAW_FILE = RAW_DATA_DIR / "kakao_terminals_raw.csv"


def main():
    load_dotenv(ENV_PATH)
    kakao_key = os.getenv("KAKAO_REST_API")

    if not kakao_key:
        raise ValueError(".env에 KAKAO_REST_API가 설정되어 있지 않습니다.")

    RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)
    regions, code_to_name, name_to_code, sido_name_to_code = load_regions(REGION_FILE)
    kakao = CachedKakao(kakao_key, INTERIM_DIR / "kakao_terminal_cache.json")

    terminals = fetch_kakao_terminals(
        kakao,
        regions,
        code_to_name,
        name_to_code,
        sido_name_to_code,
    )
    save_data(pd.DataFrame(terminals), RAW_FILE)

    print()
    print("수집 완료")


if __name__ == "__main__":
    main()
