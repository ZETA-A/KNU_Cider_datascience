from pathlib import Path
import sys

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR.parents[1]))
from functions.kakao_client import KakaoClient, read_key
from functions.collect_halls import collect_halls
from functions.collect_routes import collect_routes
from functions.save_data import save_data

RAW_DIR = BASE_DIR / 'data' / 'raw'
CODE_DIR = BASE_DIR.parent / 'region_code' / 'data' / 'processed'
OUTPUT_FILE = BASE_DIR / 'data' / 'processed' / 'public_transit_from_seoul.csv'
MAX_CALLS_PER_API_PER_DAY = 500


def main():
    reference = pd.read_csv(CODE_DIR / 'region_codes.csv', dtype=str, keep_default_na=False)
    if reference.region_code.duplicated().any():
        raise ValueError('공통 지역 코드 중복')
    client = KakaoClient(read_key(BASE_DIR.parent / '.env'), RAW_DIR, MAX_CALLS_PER_API_PER_DAY)
    origin, halls = collect_halls(client, reference, CODE_DIR / 'region_crosswalk.csv')
    save_data(halls, RAW_DIR / 'city_halls.csv')
    result = collect_routes(client, origin, halls, RAW_DIR)
    if len(result) != len(reference) or result.region_code.duplicated().any():
        raise ValueError('최종 지역 수·중복 오류')
    save_data(result, OUTPUT_FILE)
    print(result.collection_status.value_counts().to_string())
    print('수집·전처리 완료')


if __name__ == '__main__':
    main()
