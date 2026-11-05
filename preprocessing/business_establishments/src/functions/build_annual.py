import pandas as pd

from functions.industry_categories import COUNT_COLUMNS, INDUSTRY_COLUMNS
from functions.validate_counts import validate_counts


def build_annual(records, reference, years):
    rows = []
    for (year, code), group in records.groupby(['year', 'region_code'], sort=True):
        municipality = group[~group.is_general_district]
        districts = group[group.is_general_district]
        if len(municipality) != 1:
            raise ValueError(f'{year} {code}: 시군구 합계가 1행이어야 합니다.')
        selected = municipality.iloc[0]
        if not districts.empty:
            for column in COUNT_COLUMNS:
                validate_counts(districts[column].tolist(), selected[column], f'{year} {code} {column} 일반구')
        rows.append(selected[['year', 'region_code', 'province', 'region', *COUNT_COLUMNS]].to_dict())
    result = pd.DataFrame(rows).sort_values(['year', 'region_code']).reset_index(drop=True)
    expected = {(year, code) for year in years for code in reference.region_code}
    actual = set(zip(result.year, result.region_code))
    if expected != actual or result.duplicated(['year', 'region_code']).any():
        raise ValueError(f'지역·연도 누락 {len(expected - actual)}건, 초과 {len(actual - expected)}건')
    selected = records[~records.is_general_district]
    for (year, province), group in selected.groupby(['year', 'source_province']):
        for column in COUNT_COLUMNS:
            control = group[f'province_{column}']
            if control.nunique(dropna=False) != 1:
                raise ValueError(f'{year} {province}: {column} 광역단체 기준값 불일치')
            validate_counts(group[column].tolist(), control.iloc[0], f'{year} {province} {column} 광역단체')
    for row in result.to_dict('records'):
        validate_counts([row[column] for column in INDUSTRY_COLUMNS.values()], row['business_establishment_count'],
                        f"{row['year']} {row['region_code']} 대분류")
    result[COUNT_COLUMNS] = result[COUNT_COLUMNS].astype('Int64')
    missing = result[list(INDUSTRY_COLUMNS.values())].isna()
    print(f'[CHECK] 대분류 결측 {missing.sum().sum()}개 셀, {missing.any(axis=1).sum()}행')
    print(f'[CHECK] {len(reference)}개 지역 × {len(years)}년, 중복·누락·19개 대분류·일반구·광역단체 합계 검증 완료')
    return result
