import pandas as pd


def aggregate(df: pd.DataFrame, reference: pd.DataFrame, years: tuple[int, ...]):
    if reference.region_code.duplicated().any() or not set(df.region_code) <= set(reference.region_code):
        raise ValueError('공통 코드표 중복·연결 오류')
    types = df.attrs['types'].copy()
    if '' in types:
        types.remove('')
    type_columns = {kind: f'restaurant_count_{kind}' for kind in types}
    type_columns[''] = 'restaurant_count_미분류'
    frames = []
    previous = None
    for year in (min(years) - 1, *years):
        cutoff = pd.Timestamp(year, 12, 31)
        permitted = df.permit_date.le(cutoff)
        unknown = permitted & df['영업상태명'].eq('폐업') & df.closure_date.isna()
        active = permitted & ~unknown & (df.closure_date.isna() | df.closure_date.gt(cutoff))
        result = reference[['region_code', 'province', 'region']].copy()
        result.insert(0, 'year', year)
        def count(mask):
            return result.region_code.map(df.loc[mask].groupby('region_code').size()).fillna(0).astype('int64')
        result['restaurant_count_estimate'] = count(active)
        result['uncertain_restaurant_count'] = count(unknown)
        result['new_license_count'] = count(df.permit_date.dt.year.eq(year))
        result['closure_count'] = count(df.closure_date.dt.year.eq(year))
        stock = result.set_index('region_code').restaurant_count_estimate
        result['growth_rate_pct'] = result.region_code.map((stock - previous).div(previous.where(previous.ne(0))) * 100).round(4) if previous is not None else float('nan')
        for kind, column in type_columns.items():
            result[column] = count(active & df['업태구분명'].eq(kind))
        if not result[list(type_columns.values())].sum(axis=1).eq(result.restaurant_count_estimate).all():
            raise ValueError('업태별 수와 총수 불일치')
        if previous is not None:
            balance = stock - previous
            expected = (result.set_index('region_code').new_license_count - result.set_index('region_code').closure_count)
            unknown_new = df.loc[unknown & df.permit_date.dt.year.eq(year)].groupby('region_code').size().reindex(stock.index, fill_value=0)
            if not balance.eq(expected - unknown_new).all():
                raise ValueError('신규·폐업·연말 업소 수 증감 불일치')
        previous = stock
        if year in years:
            print(f'[CHECK] {year}: 추정 {stock.sum():,}개, 폐업시점 미상 {result.uncertain_restaurant_count.sum()}개')
            frames.append(result)
    return pd.concat(frames, ignore_index=True).sort_values(['year', 'region_code'])
