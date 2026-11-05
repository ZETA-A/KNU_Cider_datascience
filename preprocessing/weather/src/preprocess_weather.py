from pathlib import Path
import sys
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR.parents[1]))
from functions.stations import build_stations
from functions.aggregate_weather import aggregate_weather
from functions.save_data import save_data
from functions.region_points import build_region_points

RAW_DIR = BASE_DIR / 'data' / 'raw'
CODE_DIR = BASE_DIR.parent / 'region_code' / 'data' / 'processed'
OUTPUT_FILE = BASE_DIR / 'data' / 'processed' / 'weather_annual_2023_2025.csv'
YEARS = (2023, 2024, 2025)
RAIN_THRESHOLD_MM = 0.1
MAX_EXTERNAL_DISTANCE_KM = 50
BLANK_RAIN_AS_ZERO = True
MIN_TEMPERATURE_COVERAGE = 0.95
MIN_MONTHLY_TEMPERATURE_COVERAGE = 0.8


def main():
    reference = pd.read_csv(CODE_DIR / 'region_codes.csv', dtype=str)
    if reference.region_code.duplicated().any():
        raise ValueError('공통 지역 코드 중복')
    stations = build_stations(RAW_DIR, CODE_DIR / 'region_crosswalk.csv', YEARS)
    points = build_region_points(RAW_DIR, CODE_DIR, reference)
    result, mapping, quality = aggregate_weather(RAW_DIR, stations, reference, points, YEARS, RAIN_THRESHOLD_MM, MAX_EXTERNAL_DISTANCE_KM, BLANK_RAIN_AS_ZERO, MIN_TEMPERATURE_COVERAGE, MIN_MONTHLY_TEMPERATURE_COVERAGE)
    save_data(stations, RAW_DIR / "stations.csv", RAW_DIR)
    save_data(points, RAW_DIR / "region_points.csv", RAW_DIR)
    save_data(mapping, RAW_DIR / 'region_station_mapping.csv', RAW_DIR)
    save_data(quality, RAW_DIR / 'station_annual_quality.csv', RAW_DIR)
    save_data(result, OUTPUT_FILE, RAW_DIR)
    print('전처리 완료')


if __name__ == '__main__':
    main()
