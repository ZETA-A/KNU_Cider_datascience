from pathlib import Path
import sys

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR.parents[1]))
from functions.collect_daily import read_service_key, collect_daily
from functions.stations import collect_station_metadata, build_stations
from functions.region_points import collect_region_coordinates

RAW_DIR = BASE_DIR / 'data' / 'raw'
ENV_FILE = BASE_DIR.parent / '.env'
CODE_FILE = BASE_DIR.parent / 'region_code' / 'data' / 'processed' / 'region_crosswalk.csv'
YEARS = (2023, 2024, 2025)


def main():
    key = read_service_key(ENV_FILE)
    if not (RAW_DIR / 'station_list.json').exists() or not (RAW_DIR / 'station_history.csv').exists():
        collect_station_metadata(RAW_DIR)
    if not (RAW_DIR / 'region_coordinate_source.csv').exists():
        collect_region_coordinates(RAW_DIR)
    stations = build_stations(RAW_DIR, CODE_FILE, YEARS)
    stations.to_csv(RAW_DIR / 'stations.csv', index=False, encoding='utf-8-sig')
    collect_daily(stations, YEARS, key, RAW_DIR)
    print('수집 완료')


if __name__ == '__main__':
    main()
