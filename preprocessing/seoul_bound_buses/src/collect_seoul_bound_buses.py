from pathlib import Path
import hashlib
import json

import pandas as pd

from functions.tago_client import TagoClient, now, read_keys
from functions.collect_schedules import collect_code_tables, collect_schedules
from functions.save_data import save_data

BASE_DIR = Path(__file__).resolve().parent.parent
REFERENCE_DATE = now().strftime('%Y%m%d')
RAW_DIR = BASE_DIR / 'data' / 'raw' / REFERENCE_DATE
WORKERS = 4
MAX_CALLS_PER_SERVICE_PER_DAY = 9500


def main():
    client = TagoClient(read_keys(BASE_DIR.parent / '.env'), RAW_DIR, MAX_CALLS_PER_SERVICE_PER_DAY)
    tables = collect_code_tables(client)
    save_data(pd.concat(tables.values(), ignore_index=True), RAW_DIR / 'terminals.csv')
    records, pairs = collect_schedules(client, tables, REFERENCE_DATE, WORKERS)
    save_data(records, RAW_DIR / 'schedules.csv')
    save_data(pairs, RAW_DIR / 'query_pairs.csv')
    manifest = dict(reference_date=REFERENCE_DATE, pairs=len(pairs), returned_rows=len(records), files={name: hashlib.sha256((RAW_DIR / name).read_bytes()).hexdigest() for name in ['terminals.csv', 'schedules.csv', 'query_pairs.csv']})
    (RAW_DIR / 'collection_complete.json').write_text(json.dumps(manifest, indent=2))
    print('수집 완료')


if __name__ == '__main__':
    main()
