from datetime import datetime
import hashlib
import json
from pathlib import Path
from zoneinfo import ZoneInfo

from functions.heritage_client import HeritageClient, now
from functions.collect_reference import collect_reference
from functions.collect_records import collect_lists, collect_details
from functions.save_data import save_data
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
COLLECTION_DATE = datetime.now(ZoneInfo('Asia/Seoul')).strftime('%Y%m%d')
RAW_DIR = BASE_DIR / 'data' / 'raw' / COLLECTION_DATE
PAGE_SIZE = 1000
WORKERS = 8
EXCLUDED_DETAIL_CODES = {'15', '16', '55', '66', '17', '22', '80'}


def main():
    client = HeritageClient(RAW_DIR)
    kinds, provinces, regions = collect_reference(client)
    save_data(kinds, RAW_DIR / 'kind_codes.csv')
    save_data(provinces, RAW_DIR / 'province_codes.csv')
    save_data(regions, RAW_DIR / 'region_codes.csv')
    listings = collect_lists(client, PAGE_SIZE)
    observed = listings[['ccbaKdcd', 'ccmaName']].drop_duplicates()
    observed['documented'] = observed.ccbaKdcd.isin(kinds.code)
    save_data(observed, RAW_DIR / 'observed_kind_codes.csv')
    save_data(listings, RAW_DIR / 'heritage_list.csv')
    selected = listings[~listings.ccbaKdcd.isin(EXCLUDED_DETAIL_CODES)]
    detailed = collect_details(client, selected, WORKERS)
    excluded = listings[listings.ccbaKdcd.isin(EXCLUDED_DETAIL_CODES)]
    details = pd.concat([detailed, excluded], ignore_index=True).fillna('')
    save_data(details, RAW_DIR / 'heritage_details.csv')
    files = ['kind_codes.csv', 'province_codes.csv', 'region_codes.csv', 'heritage_list.csv', 'heritage_details.csv', 'details.jsonl']
    manifest = dict(completed_at=now(), collection_date=COLLECTION_DATE, records=len(details), detailed_records=len(detailed), excluded_without_detail=len(excluded), files={name: hashlib.sha256((RAW_DIR / name).read_bytes()).hexdigest() for name in files})
    (RAW_DIR / 'collection_complete.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
    print('수집 완료')


if __name__ == '__main__':
    main()
