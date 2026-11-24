import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
MODEL_DIR = Path(__file__).resolve().parent


def load_data(path=None):
    path = Path(path) if path else MODEL_DIR / 'data/region_features.csv'
    if not path.is_file():
        raise ValueError('통합 CSV가 없습니다. python3 model/SeungHyeon/analysis/build_region_data.py를 먼저 실행하세요.')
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


def load_annual():
    path = MODEL_DIR / 'data/region_year.csv'
    if not path.exists():
        return pd.DataFrame()
    annual = pd.read_csv(path, dtype={'region_code': str})
    if annual.duplicated(['region_code','year']).any():
        raise ValueError('연도별 통합 자료에 중복된 지역·연도가 있습니다.')
    return annual


def add_changes(frame, catalog, annual):
    frame, catalog = frame.copy(), {key:dict(value) for key,value in catalog.items()}
    for column, group, label, end in [
        ('population','인구·지역 여건','인구 변화율',2025),
        ('total_tourist_count','방문자','외지인 방문자 변화율',2025),
        ('business_establishment_count','산업','사업체 변화율',2024),
        ('accommodation_count','숙박','숙박업소 변화율',2025),
        ('restaurant_count_estimate','음식점','음식점 변화율',2025),
    ]:
        if annual.empty or column not in annual:
            continue
        pivot=annual.pivot(index='region_code',columns='year',values=column)
        if 2023 not in pivot or end not in pivot:
            continue
        metric=column+'_change_since_2023'
        frame[metric]=(100*(pivot[end].div(pivot[2023].where(pivot[2023].gt(0)))-1)).reindex(frame.index)
        catalog[metric]={'group':group,'label':label,'unit':'%','reference':f'2023~{end}'}
    return frame,catalog


def add_seasonality(frame, catalog):
    frame, catalog = frame.copy(), dict(catalog)
    source=ROOT/'preprocessing/result'
    monthly_path=source/'visitor_monthly_2023_2025.csv'
    daily_path=source/'visitor_daily_2023_2025.csv'
    if monthly_path.exists():
        monthly=pd.read_csv(monthly_path,dtype={'region_code':str}).query('year == 2025')
        if monthly.duplicated(['region_code','month']).any():
            raise ValueError('방문자 월별 자료에 중복된 지역·월이 있습니다.')
        months=monthly.pivot(index='region_code',columns='month',values='total_tourist_count').reindex(columns=range(1,13)).dropna()
        total=months.sum(axis=1)
        frame['peak_month_share']=(100*months.apply(lambda x:x.nlargest(3).sum(),axis=1).div(total.where(total.gt(0)))).reindex(frame.index)
        catalog['peak_month_share']={'group':'방문자','label':'방문 상위 3개월 비중','unit':'%','reference':'2025'}
    if daily_path.exists():
        daily=pd.read_csv(daily_path,dtype={'region_code':str}).query('year == 2025').copy()
        if daily.duplicated(['region_code','date']).any():
            raise ValueError('방문자 일별 자료에 중복된 지역·날짜가 있습니다.')
        daily['date']=pd.to_datetime(daily['date'])
        daily=daily.loc[daily.date.between('2025-01-01','2025-12-31')]
        complete=daily.groupby('region_code').agg(days=('date','nunique'),valid=('total_tourist_count','count'))
        daily=daily.loc[daily.region_code.isin(complete.index[complete.days.eq(365)&complete.valid.eq(365)])]
        daily['weekend']=daily.date.dt.dayofweek.ge(5)
        means=daily.groupby(['region_code','weekend']).total_tourist_count.mean().unstack().reindex(columns=[False,True])
        frame['weekend_ratio']=means[True].div(means[False].where(means[False].gt(0))).reindex(frame.index)
        catalog['weekend_ratio']={'group':'방문자','label':'평일 대비 주말 방문','unit':'배','reference':'2025'}
    return frame,catalog


def input_paths():
    return [MODEL_DIR/'data/region_features.csv',MODEL_DIR/'data/region_year.csv',
            ROOT/'preprocessing/result/visitor_monthly_2023_2025.csv',
            ROOT/'preprocessing/result/visitor_daily_2023_2025.csv']


def input_revision():
    return tuple((str(path.relative_to(ROOT)),path.stat().st_mtime_ns,path.stat().st_size) for path in input_paths() if path.exists())
