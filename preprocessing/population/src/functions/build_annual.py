import pandas as pd


def build_annual(df: pd.DataFrame, reference: pd.DataFrame, years: tuple[int, ...]) -> pd.DataFrame:
    if df.duplicated(['year', 'source_code', 'source_region']).any():
        raise ValueError('원본 지역·연도 중복')
    rows = []
    for (year, code), group in df.groupby(['year', 'region_code'], sort=True):
        city = group[group.source_region.eq(group.region)]
        districts = group[~group.source_region.eq(group.region)]
        active = city[city.population.gt(0)]
        if len(active) != 1:
            raise ValueError(f'{year} {code}: 유효한 시군구 연말 인구 {len(active)}건')
        selected = active.iloc[0]
        if districts.population.gt(0).any() and districts.population.sum() != selected.population:
            raise ValueError(f'{year} {code}: 일반구 합계와 상위 시 인구 불일치')
        rows.append(selected[['year', 'region_code', 'province', 'region', 'population']].to_dict())
    result = pd.DataFrame(rows).sort_values(['year', 'region_code']).reset_index(drop=True)
    expected = {(year, code) for year in years for code in reference.region_code}
    actual = set(zip(result.year, result.region_code))
    if actual != expected:
        raise ValueError(f'기준 지역 누락 {len(expected - actual)}건, 초과 {len(actual - expected)}건')
    print(f'[CHECK] {len(reference)}개 지역 × {len(years)}년, 중복·누락·일반구 합계 검증 완료')
    return result
