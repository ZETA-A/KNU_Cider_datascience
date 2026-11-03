import hashlib
import json
from pathlib import Path
import sys

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR.parents[1]))

from functions.classify_records import classify_records
from functions.map_regions import map_regions
from functions.aggregate_heritage import aggregate_heritage
from functions.save_data import save_data
from functions.freeze_reference import freeze_reference
from functions.apply_reviewed_sources import apply_reviewed_sources

COLLECTION_DATE = '20261103'
RAW_DIR = BASE_DIR / 'data' / 'raw' / COLLECTION_DATE
CODE_DIR = BASE_DIR.parent / 'region_code' / 'data'
YEARS = (2023, 2024, 2025)
OUTPUT_FILE = BASE_DIR / 'data' / 'processed' / 'cultural_heritage_annual_2023_2025.csv'


def main():
    manifest = json.loads((RAW_DIR / 'collection_complete.json').read_text())
    for name, digest in manifest['files'].items():
        if hashlib.sha256((RAW_DIR / name).read_bytes()).hexdigest() != digest:
            raise ValueError('수집 원본 해시 불일치')
    records = pd.read_csv(RAW_DIR / 'heritage_details.csv', dtype=str, keep_default_na=False)
    if len(records) != manifest['records']:
        raise ValueError('수집 완료 건수 불일치')
    sources = freeze_reference(CODE_DIR, RAW_DIR)
    reference = pd.read_csv(sources['regions'], dtype=str)
    records, classification = classify_records(records)
    save_data(classification, RAW_DIR / 'classification.csv')
    records = map_regions(records, sources['crosswalk'], sources['legal'])
    records = apply_reviewed_sources(records, BASE_DIR / 'src' / 'reference', sources['crosswalk'], RAW_DIR)
    result, report = aggregate_heritage(records, reference, YEARS, RAW_DIR, COLLECTION_DATE)
    if len(result) != len(reference) * len(YEARS):
        raise ValueError('최종 연도·지역 수 오류')
    save_data(result, OUTPUT_FILE)
    print(report)
    print('전처리 완료')


if __name__ == '__main__':
    main()
