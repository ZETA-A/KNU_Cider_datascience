PIPELINES = {
    'region_code': ('preprocess_region_codes.py', ['region_codes.csv', 'region_crosswalk.csv'], False),
    'accommodations': ('preprocess_accommodations.py', ['accommodation_annual_2023_2025.csv'], False),
    'bus_terminal': ('preprocess_bus.py', ['bus_terminal.csv'], True),
    'business_establishments': ('preprocess_business_establishments.py', ['business_establishments_annual_2023_2024.csv'], True),
    'coastal': ('preprocess_coastal.py', ['coastal.csv'], True),
    'cultural_facilities': ('preprocess_cultural_facilities.py', ['cultural_facilities_annual_2023_2025.csv'], True),
    'cultural_heritage': ('preprocess_cultural_heritage.py', ['cultural_heritage_annual_2023_2025.csv'], True),
    'festivals': ('preprocess_festivals.py', ['festival_annual_2023_2025.csv'], False),
    'highway_ic': ('preprocess_highway_ic.py', ['highway_ic_accessibility.csv'], True),
    'land_size': ('preprocess_land_size.py', ['land_size.csv'], True),
    'population': ('preprocess_population.py', ['population_annual_2023_2025.csv'], True),
    'public_transit': (None, ['public_transit_from_seoul.csv'], True),
    'rail': ('process_rail.py', ['station_classification.csv'], False),
    'restaurants': ('preprocess_restaurants.py', ['restaurants_annual_2023_2025.csv'], True),
    'seoul_bound_buses': ('preprocess_seoul_bound_buses.py', ['seoul_bound_buses.csv'], True),
    'seoul_driving_time': (None, ['seoul_driving_time_ors.csv'], True),
    'subway': ('preprocess_subway.py', ['subway.csv'], True),
    'tourism_analysis': ('preprocess_visitors.py', ['visitor_daily_2023_2025.csv', 'visitor_monthly_2023_2025.csv', 'visitor_annual_2023_2025.csv'], False),
    'tourism_resources': ('preprocess_resources.py', ['tourism_resource_counts.csv'], False),
    'weather': ('preprocess_weather.py', ['weather_annual_2023_2025.csv'], True),
}

PIPELINES = {name: dict(script=script, outputs=outputs, needs_codes=codes)
             for name, (script, outputs, codes) in PIPELINES.items()}

if len({filename for config in PIPELINES.values() for filename in config['outputs']}) != sum(len(config['outputs']) for config in PIPELINES.values()):
    raise ValueError('취합할 결과 파일명이 중복됩니다.')
