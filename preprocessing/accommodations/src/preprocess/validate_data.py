import pandas as pd

from preprocess.aggregate import annual_masks
from preprocess.columns import ACCOMMODATION_TYPE_COLUMNS


def validate_data(df, annual, reference, start_year, end_year):
    if len(annual) != len(reference) * (end_year-start_year+1) or annual.duplicated(["year","region_code"]).any():
        raise ValueError("지역·연도 행 누락 또는 중복")
    if not annual.region_code.isin(reference.region_code).all():
        raise ValueError("기준 밖 지역 코드")
    if not annual[list(ACCOMMODATION_TYPE_COLUMNS.values())].sum(axis=1).eq(annual.accommodation_count).all():
        raise ValueError("지역·연도별 업태 합계와 전체 업소 수가 다릅니다.")
    for year in range(start_year,end_year+1):
        part = annual.loc[annual.year.eq(year)]
        confirmed, uncertain = annual_masks(df,year)
        for name, column in ACCOMMODATION_TYPE_COLUMNS.items():
            expected = df.loc[confirmed & df["업태구분명"].eq(name)].groupby("region_code").size()
            if not part.set_index("region_code")[column].eq(expected.reindex(part.region_code,fill_value=0)).all():
                raise ValueError(f"{year}년 {name or '미기재'} 지역별 집계 불일치")
        if part.accommodation_count.sum() != confirmed.sum() or part.uncertain_accommodation_count.sum() != uncertain.sum():
            raise ValueError("연말 추정치 합계 불일치")
        if part.new_accommodation_count.sum() != df.permit_date.dt.year.eq(year).sum() or part.closed_accommodation_count.sum() != df.closure_date.dt.year.eq(year).sum():
            raise ValueError("신규·폐업 집계 불일치")
        print(f"[CHECK] {year}: 연말 {confirmed.sum():,}, 신규 {part.new_accommodation_count.sum():,}, 폐업 {part.closed_accommodation_count.sum():,}, 불확실 {uncertain.sum()}")
