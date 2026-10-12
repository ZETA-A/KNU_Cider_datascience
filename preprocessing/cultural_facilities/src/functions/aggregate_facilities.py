import re

import pandas as pd

from functions.load_facilities import FACILITY_TYPES


def aggregate_facilities(df: pd.DataFrame, reference: pd.DataFrame, years: tuple[int, ...]) -> pd.DataFrame:
    if reference.region_code.duplicated().any() or not reference.region_code.str.fullmatch(r'[0-9]{5}').all():
        raise ValueError('공통 지역 코드표 중복·형식 오류')
    if reference.empty:
        raise ValueError('공통 지역 코드표 없음')
    df = df.copy()
    df['name_key'] = df.name.map(lambda value: re.sub(r'\s+', '', value))
    df['address_key'] = df.address.map(lambda value: re.sub(r'\s+', '', value))
    identity = ['year', 'facility_type', 'region_code', 'name_key']
    duplicates = df[df.duplicated(identity, keep=False)]
    if not duplicates.empty and duplicates.groupby(identity).address_key.nunique().gt(1).any():
        raise ValueError('같은 지역·이름의 시설에 서로 다른 주소가 있습니다. 원본을 검토하세요.')
    before = len(df)
    df = df.drop_duplicates(identity)
    print(f'[CHECK] 같은 유형·지역·시설명·주소 중복 {before - len(df)}행 제외')
    if not set(df.region_code) <= set(reference.region_code):
        raise ValueError('공통 코드표에 없는 지역')
    count_columns = [column for column, _ in FACILITY_TYPES.values()]
    counts = df.groupby(['year', 'region_code', 'count_column']).size().unstack(fill_value=0)
    base = pd.concat([reference.assign(year=year) for year in years], ignore_index=True)
    result = base[['year', 'region_code', 'province', 'region']].merge(
        counts.reset_index(), on=['year', 'region_code'], how='left', validate='one_to_one',
    )
    result[count_columns] = result[count_columns].fillna(0).astype('int64')
    result['cultural_facility_count'] = result[count_columns].sum(axis=1)
    for year in years:
        for column in count_columns:
            expected = len(df[df.year.eq(year) & df.count_column.eq(column)])
            if result.loc[result.year.eq(year), column].sum() != expected:
                raise ValueError(f'{year} {column}: 원본과 집계 건수 불일치')
        print(f'[CHECK] {year}: {result.loc[result.year.eq(year), "cultural_facility_count"].sum():,}개')
    return result[['year', 'region_code', 'province', 'region', 'cultural_facility_count', *count_columns]].sort_values(['year', 'region_code']).reset_index(drop=True)
