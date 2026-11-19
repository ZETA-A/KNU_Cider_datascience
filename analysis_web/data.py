import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def load_data(path=None):
    path = Path(path) if path else ROOT / 'analysis/data/region_features.csv'
    if not path.is_file():
        raise ValueError('통합 CSV가 없습니다. python3 analysis/build_region_data.py를 먼저 실행하세요.')
    frame = pd.read_csv(path, dtype={'region_code': str}).set_index('region_code').copy()
    if frame.index.has_duplicates or frame.index.isna().any():
        raise ValueError('지역코드가 중복되거나 비어 있습니다.')
    frame['지역명'] = frame['province'] + ' ' + frame['region']
    catalog = json.loads(Path(__file__).with_name('catalog.json').read_text())
    catalog = {key: value for key, value in catalog.items() if key in frame}
    statuses = {
        'public_transit_status': ('ok', ['public_transit_minutes_from_seoul', 'transfer_count', 'reported_walk_seconds', 'distance_m']),
        'driving_status': ('success', ['driving_minutes', 'driving_km']),
        'seoul_bus_status': ('observed_schedules_only', ['seoul_bound_bus_count', 'express_bus_count', 'intercity_bus_count']),
    }
    for status, (accepted, columns) in statuses.items():
        if status in frame:
            for column in columns:
                if column in frame:
                    frame[column] = frame[column].where(frame[status].eq(accepted))
    for column in catalog:
        frame[column] = pd.to_numeric(frame[column], errors='coerce').replace([np.inf, -np.inf], np.nan)
    return frame, catalog


def transform_values(frame, catalog, selected, modes):
    values = frame[selected].copy()
    for column in selected:
        mode = modes.get(column, '실제 값')
        if mode == '구성비':
            denominator = frame[catalog[column]['total']]
            values[column] = 100 * values[column].div(denominator.where(denominator.gt(0)))
        elif mode == '인구 1만 명당':
            values[column] = 10000 * values[column].div(frame.population.where(frame.population.gt(0)))
        elif mode == '면적 1㎢당':
            values[column] = values[column].div(frame.area_km2.where(frame.area_km2.gt(0)))
    return values.replace([np.inf, -np.inf], np.nan)


def available_modes(metric):
    modes = ['실제 값']
    if metric.get('total'):
        modes.append('구성비')
    if metric['unit'] in ['개', '명', '건'] and metric['group'] != '자료 품질':
        modes += ['인구 1만 명당', '면적 1㎢당']
    return modes
