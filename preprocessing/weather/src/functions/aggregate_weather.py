import calendar
import hashlib
import json

import numpy as np
import pandas as pd

from functions.map_regions import map_regions


def aggregate_weather(raw_dir, stations, reference, points, years, rain_threshold, max_distance_km, blank_rain_as_zero, min_temperature_coverage=0.95, min_monthly_temperature_coverage=0.8):
    if rain_threshold <= 0:
        raise ValueError('강수일수 임계값은 양수여야 합니다.')
    marker = raw_dir / 'collection_complete.json'
    if not marker.exists():
        raise FileNotFoundError('수집 완료 표식이 없습니다. 실패한 수집을 전처리하지 않습니다.')
    manifest = json.loads(marker.read_text())
    if manifest['years'] != list(years) or len(manifest['files']) != len(stations) * len(years):
        raise ValueError('수집 연도·파일 수 불일치')
    summaries = []
    observed = set()
    for entry in manifest['files']:
        path = raw_dir / entry['path']
        if hashlib.sha256(path.read_bytes()).hexdigest() != entry['sha256']:
            raise ValueError('수집 원본 해시 불일치')
        saved = json.loads(path.read_text())
        station_id, year = saved['station_id'], saved['year']
        if (station_id, year) in observed or station_id not in set(stations.station_id) or year not in years:
            raise ValueError('수집 원본 관측소·연도 중복·불일치')
        observed.add((station_id, year))
        frame = pd.DataFrame(saved['records'])
        expected = 366 if calendar.isleap(year) else 365
        blank_days = 0
        if frame.empty:
            dates, temperature, rain = pd.Series(dtype='datetime64[ns]'), pd.Series(dtype=float), pd.Series(dtype=float)
        else:
            if not {'tm', 'stnId', 'avgTa', 'sumRn'} <= set(frame.columns):
                raise ValueError('ASOS 필수 응답 필드 변경')
            dates = pd.to_datetime(frame.tm, format='%Y-%m-%d', errors='coerce')
            if dates.isna().any() or dates.duplicated().any() or not dates.dt.year.eq(year).all() or not frame.stnId.astype(str).eq(station_id).all():
                raise ValueError('원본 날짜·관측소 오류')
            def numeric(column):
                text = frame[column].fillna('').astype(str).str.strip()
                value = pd.to_numeric(text.mask(text.eq('')), errors='coerce')
                if (text.ne('') & (value.isna() | ~np.isfinite(value))).any():
                    raise ValueError(f'{column} 숫자 형식 오류')
                return value.mask(value.le(-99)), text.eq('')
            temperature, _ = numeric('avgTa')
            rain, blank = numeric('sumRn')
            blank_days = int(blank.sum())
            if blank_rain_as_zero:
                rain = rain.mask(blank, 0)
            if rain.lt(0).any():
                raise ValueError('음수 강수량 오류')
        temp_days, rain_days = int(temperature.notna().sum()), int(rain.notna().sum())
        full_dates = len(dates) == expected
        temperature_complete = full_dates and temp_days == expected
        monthly_coverage = []
        for month in range(1, 13):
            valid = int(temperature.loc[dates.dt.month.eq(month)].notna().sum()) if len(dates) else 0
            monthly_coverage.append(valid / calendar.monthrange(year, month)[1])
        temperature_usable = temp_days / expected >= min_temperature_coverage and min(monthly_coverage) >= min_monthly_temperature_coverage
        rain_complete = full_dates and rain_days == expected
        summaries.append(dict(station_id=station_id, year=year, expected_days=expected, observed_days=len(dates), missing_date_days=expected - len(dates), temperature_valid_days=temp_days, precipitation_valid_days=rain_days, precipitation_blank_days=blank_days, precipitation_numeric_days=rain_days - blank_days if blank_rain_as_zero else rain_days, temperature_coverage=round(temp_days / expected, 6), minimum_monthly_temperature_coverage=round(min(monthly_coverage), 6), temperature_is_estimate=not temperature_complete, mean_temperature_c=round(float(temperature.mean()), 4) if temperature_usable else None, annual_precipitation_mm_estimate=round(float(rain.sum(min_count=1)), 1) if rain_complete else None, precipitation_days_estimate=int(rain.ge(rain_threshold).sum()) if rain_complete else None, complete_year=temperature_usable and rain_complete))
    quality = pd.DataFrame(summaries)
    mapping = map_regions(stations, quality, reference, points, max_distance_km)
    output = pd.concat([mapping.assign(year=year) for year in years], ignore_index=True).merge(quality.drop(columns='complete_year'), on=['station_id', 'year'], how='left', validate='many_to_one')
    for year in years:
        output.loc[output.year.eq(year), 'expected_days'] = 366 if calendar.isleap(year) else 365
    output['rain_threshold_mm'] = rain_threshold
    output['blank_rain_assumed_zero'] = blank_rain_as_zero
    output['quality_status'] = 'unmapped'
    present = output.station_id.notna()
    output.loc[present, 'quality_status'] = 'incomplete'
    complete = output.temperature_valid_days.eq(output.expected_days) & output.precipitation_valid_days.eq(output.expected_days)
    output.loc[complete, 'quality_status'] = 'complete_under_rain_assumption' if blank_rain_as_zero else 'complete'
    usable = output.mean_temperature_c.notna() & output.annual_precipitation_mm_estimate.notna()
    output.loc[usable & ~complete, 'quality_status'] = 'usable_with_temperature_gaps'
    output['terrain_review_required'] = output.external_station.eq(True)
    count_columns = ['expected_days', 'observed_days', 'missing_date_days', 'temperature_valid_days', 'precipitation_valid_days', 'precipitation_blank_days', 'precipitation_numeric_days', 'precipitation_days_estimate', 'local_station_count']
    for column in count_columns:
        output[column] = output[column].astype('Int64')
    columns = ['year', 'region_code', 'province', 'region']
    output = output[columns + [c for c in output.columns if c not in columns]]
    return output.sort_values(['year', 'region_code']), mapping, quality
