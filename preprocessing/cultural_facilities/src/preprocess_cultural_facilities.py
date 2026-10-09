from pathlib import Path
import sys

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR.parents[1]))

from functions.load_facilities import load_facilities
from functions.map_regions import map_regions
from functions.aggregate_facilities import aggregate_facilities
from functions.save_data import save_data

RAW_DIR = BASE_DIR / 'data' / 'raw'
CODE_DIR = BASE_DIR.parent / 'region_code' / 'data' / 'processed'
ANNUAL_FILE = BASE_DIR / 'data' / 'processed' / 'cultural_facilities_annual_2023_2025.csv'
YEARS = (2023, 2024, 2025)


def main():
    reference = pd.read_csv(CODE_DIR / 'region_codes.csv', dtype=str)
    df = load_facilities(RAW_DIR, YEARS)
    df = map_regions(df, CODE_DIR / 'region_crosswalk.csv')
    annual = aggregate_facilities(df, reference, YEARS)
    save_data(annual, ANNUAL_FILE)
    print('\n전처리 완료')


if __name__ == '__main__':
    main()
