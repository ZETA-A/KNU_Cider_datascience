from pathlib import Path
import sys
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR.parents[1]))
from functions.load_data import load_data
from functions.map_regions import map_regions
from functions.aggregate import aggregate
from functions.save_data import save_data

RAW_DIR = BASE_DIR / 'data' / 'raw'
RAW_FILE = RAW_DIR / 'restaurants2325.csv'
CODE_DIR = BASE_DIR.parent / 'region_code' / 'data'
OUTPUT_FILE = BASE_DIR / 'data' / 'processed' / 'restaurants_annual_2023_2025.csv'
YEARS = (2023, 2024, 2025)


def main():
    reference = pd.read_csv(CODE_DIR / 'processed' / 'region_codes.csv', dtype=str)
    df = load_data(RAW_FILE, RAW_DIR / 'date_issues.csv')
    df = map_regions(df, CODE_DIR, RAW_DIR / 'unmatched_regions.csv')
    result = aggregate(df, reference, YEARS)
    save_data(result, OUTPUT_FILE)
    print('\n전처리 완료')


if __name__ == '__main__':
    main()
