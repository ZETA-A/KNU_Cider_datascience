from pathlib import Path
import sys

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR.parents[1]))

from functions.load_population import load_population
from functions.link_regions import link_regions
from functions.build_annual import build_annual
from functions.save_data import save_data

RAW_DIR = BASE_DIR / 'data' / 'raw'
CODE_DIR = BASE_DIR.parent / 'region_code' / 'data'
ANNUAL_FILE = BASE_DIR / 'data' / 'processed' / 'population_annual_2023_2025.csv'
YEARS = (2023, 2024, 2025)


def main():
    reference = pd.read_csv(CODE_DIR / 'processed' / 'region_codes.csv', dtype=str)
    df = load_population(RAW_DIR, YEARS)
    df = link_regions(df, CODE_DIR)
    annual = build_annual(df, reference, YEARS)
    save_data(annual, ANNUAL_FILE)
    print('\n전처리 완료')


if __name__ == '__main__':
    main()
