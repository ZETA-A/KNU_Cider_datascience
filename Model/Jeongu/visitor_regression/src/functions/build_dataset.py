"""preprocessing/result의 CSV를 시군구 1행(229행) 분석용 표로 합친다.

방문자 수는 지역 간 차이가 대부분이고 연도 간 변화가 거의 없으므로
2023~2025 연평균을 사용한다. 시점이 하나뿐인 변수는 그 값을 그대로 쓴다.
"""

from pathlib import Path

import numpy as np
import pandas as pd

RESULT_DIR = Path(__file__).resolve().parents[5] / 'preprocessing' / 'result'

# 서울특별시청 좌표 (WGS84)
SEOUL_CITY_HALL = (37.5665, 126.9780)


def read(name):
    return pd.read_csv(RESULT_DIR / name, encoding='utf-8-sig', dtype={'region_code': str})


def annual_mean(name, columns):
    """연도별 파일을 지역별 3년 평균으로 줄인다."""
    data = read(name)
    return data.groupby('region_code', as_index=False)[columns].mean()


def haversine_km(lat, lon, origin):
    lat1, lon1 = np.radians(origin)
    lat2, lon2 = np.radians(lat), np.radians(lon)
    a = (np.sin((lat2 - lat1) / 2) ** 2
         + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2)
    return 6371 * 2 * np.arcsin(np.sqrt(a))


GWANGJU_2026 = {'12210': '29110', '12240': '29140', '12270': '29155',
                '12300': '29170', '12330': '29200'}
# 인천 2026 개편: 서구 > 서해구 > 검단구. 제물포구(옛 중구 내륙 + 동구)와
# 영종구는 옛 중구,동구로 나눌 수 없어 두 지역은 결측으로 둔다.
INCHEON_2026 = {'28275': '28260', '28290': '28260'}


def tourism_resources(regions):
    """관광자원 수는 2026 행정구역 코드라 2025-12-31 기준 코드로 되돌린다."""
    data = read('tourism_resource_counts.csv')[['region_code', 'region', 'total_resource_count']]
    jeonnam = regions[regions['province'] == '전라남도'].set_index('region')['region_code']

    def to_2025(row):
        code = row['region_code']
        if code in GWANGJU_2026:
            return GWANGJU_2026[code]
        if code.startswith('12'):
            return jeonnam.get(row['region'])
        if code in INCHEON_2026:
            return INCHEON_2026[code]
        if code in ('28125', '28155'):
            return None
        return code

    data['region_code'] = data.apply(to_2025, axis=1)
    data = data.dropna(subset=['region_code'])
    return data.groupby('region_code', as_index=False)['total_resource_count'].sum()


def build_dataset():
    regions = read('region_codes.csv')[['region_code', 'province', 'region']]

    # 타깃: 외지인 + 외국인 방문자 수 (현지인 제외), 3년 평균
    visitors = annual_mean('visitor_annual_2023_2025.csv', ['total_tourist_count'])
    population = annual_mean('population_annual_2023_2025.csv', ['population'])

    land = read('land_size.csv')[['region_code', 'area_km2']]
    coastal = read('coastal.csv')[['region_code', 'is_coastal']]

    # 서울 접근성: 자동차 시간은 제주·울릉이 비어 있어 모든 지역에 값이 있는
    # 시군구 대표 좌표 기준 서울시청 직선거리를 대표 변수로 쓴다.
    weather = read('weather_annual_2023_2025.csv')
    coords = weather.groupby('region_code', as_index=False)[['region_latitude', 'region_longitude']].first()
    coords['seoul_distance_km'] = haversine_km(
        coords['region_latitude'], coords['region_longitude'], SEOUL_CITY_HALL)
    weather_mean = weather.groupby('region_code', as_index=False)[
        ['mean_temperature_c', 'annual_precipitation_mm_estimate']].mean()

    festivals = annual_mean('festival_annual_2023_2025.csv', ['planned_festival_count'])
    accommodation = annual_mean('accommodation_annual_2023_2025.csv', ['accommodation_count'])
    restaurants = annual_mean('restaurants_annual_2023_2025.csv', ['restaurant_count_estimate'])
    culture = annual_mean('cultural_facilities_annual_2023_2025.csv', ['cultural_facility_count'])
    heritage = annual_mean('cultural_heritage_annual_2023_2025.csv', ['known_active_designations'])
    resources = tourism_resources(regions)
    terminals = read('bus_terminal.csv')[['region_code', 'bus_terminal_count']]
    highway = read('highway_ic_accessibility.csv')[['region_code', 'ic_count']]

    stations = read('station_classification.csv')
    ktx = (stations[stations['KTX/SRT'] & (stations['역상태'] != '폐역표기')]
           .groupby('region_code').size().rename('ktx_station_count').reset_index())

    data = regions
    for table in [visitors, population, land, coastal,
                  coords[['region_code', 'seoul_distance_km']], weather_mean,
                  festivals, accommodation, restaurants, culture, heritage,
                  resources, terminals, highway, ktx]:
        data = data.merge(table, on='region_code', how='left')

    # 축제 목록에 지역이 없는 11곳(서울 일부 구 등)과 KTX역이 없는 지역은 0으로 둔다.
    # 축제 전처리 README는 "행 없음 != 0건"이라 밝히므로 결과 해석 시 주의한다.
    data['festival_missing'] = data['planned_festival_count'].isna().astype(int)
    data['planned_festival_count'] = data['planned_festival_count'].fillna(0)
    data['ktx_station_count'] = data['ktx_station_count'].fillna(0)

    data['population_10k'] = data['population'] / 10_000
    data['visitors_10k'] = data['total_tourist_count'] / 10_000

    # 방문자·인구·면적은 지역 간 규모 차이가 수백 배라 로그를 씌운다.
    # 회귀식은 그대로 선형(OLS)이고 해석만 '%' 단위가 된다.
    data['log_visitors'] = np.log(data['visitors_10k'])
    data['log_population'] = np.log(data['population_10k'])
    data['log_area'] = np.log(data['area_km2'])
    return data
