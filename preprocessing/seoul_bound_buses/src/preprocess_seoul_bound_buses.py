from pathlib import Path
import sys

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
REPO_DIR = BASE_DIR.parents[1]
sys.path.insert(0, str(REPO_DIR))

from functions.link_terminals import link_terminals
from functions.count_schedules import count_schedules
from functions.save_data import save_data

REFERENCE_DATE = '20261103'
RAW_DIR = BASE_DIR / 'data' / 'raw' / REFERENCE_DATE
CODE_DIR = BASE_DIR.parent / 'region_code' / 'data' / 'processed'
KAKAO_ENV = BASE_DIR.parent / 'public_transit' / '.env'
OUTPUT_FILE = BASE_DIR / 'data' / 'processed' / 'seoul_bound_buses.csv'


def main():
    if not (RAW_DIR / 'collection_complete.json').exists():
        raise ValueError('전체 구간 수집 완료 후 전처리하세요.')
    schedules = pd.read_csv(RAW_DIR / 'schedules.csv', dtype=str, keep_default_na=False)
    pairs = pd.read_csv(RAW_DIR / 'query_pairs.csv', dtype={'dep_terminal_id': str, 'arr_terminal_id': str})
    reference = pd.read_csv(CODE_DIR / 'region_codes.csv', dtype=str)
    mapping = link_terminals(schedules, RAW_DIR, CODE_DIR / 'region_crosswalk.csv', KAKAO_ENV)
    save_data(mapping, RAW_DIR / 'terminal_regions.csv')
    result, report = count_schedules(schedules, pairs, mapping, reference, REFERENCE_DATE, RAW_DIR)
    if len(result) != len(reference) or result.region_code.duplicated().any():
        raise ValueError('최종 지역 수 또는 코드 중복 오류')
    save_data(result, OUTPUT_FILE)
    print(report)
    print('전처리 완료')


if __name__ == '__main__':
    main()
