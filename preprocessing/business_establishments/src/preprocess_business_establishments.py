from pathlib import Path
import sys

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR.parents[1]))

from functions.load_business import load_business
from functions.link_regions import link_regions
from functions.build_annual import build_annual
from functions.save_data import save_data

RAW_DIR = BASE_DIR / 'raw'
CODE_DIR = BASE_DIR.parent / 'region_code' / 'data' / 'processed'
ANNUAL_FILE = BASE_DIR / 'data' / 'processed' / 'business_establishments_annual_2023_2024.csv'
YEARS = (2023, 2024)


def main():
    reference = pd.read_csv(CODE_DIR / 'region_codes.csv', dtype=str)
    records = load_business(RAW_DIR, YEARS)
    linked = link_regions(records, CODE_DIR / 'region_crosswalk.csv')
    annual = build_annual(linked, reference, YEARS)
    save_data(annual, ANNUAL_FILE)
    print('\n전처리 완료')


if __name__ == '__main__':
    main()
