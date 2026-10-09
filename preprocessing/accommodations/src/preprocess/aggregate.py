import pandas as pd

from preprocess.columns import ACCOMMODATION_TYPE_COLUMNS


def annual_masks(df: pd.DataFrame, year: int):
    end = pd.Timestamp(year, 12, 31)
    permitted = df.permit_date.le(end)
    not_yet = df.permit_date.gt(end)
    ended = df.closure_date.le(end)
    surviving = df.closure_date.gt(end) | (
        df.closure_date.isna() & df["영업상태명"].eq("영업/정상")
    )
    confirmed = permitted & surviving
    uncertain = ~not_yet & ~ended & ~confirmed
    return confirmed, uncertain


def aggregate_annual(df: pd.DataFrame, reference: pd.DataFrame, start_year: int, end_year: int):
    if not df["업태구분명"].isin(ACCOMMODATION_TYPE_COLUMNS).all():
        raise ValueError("확인되지 않은 공식 업태가 있습니다. 분류표를 검토하세요.")
    records = []
    for year in range(start_year - 1, end_year + 1):
        confirmed, uncertain = annual_masks(df, year)
        flags = pd.DataFrame({
            "region_code":df.region_code,
            "accommodation_count":confirmed.astype(int),
            "uncertain_accommodation_count":uncertain.astype(int),
            "new_accommodation_count":df.permit_date.dt.year.eq(year).astype(int),
            "closed_accommodation_count":df.closure_date.dt.year.eq(year).astype(int),
        })
        for name, column in ACCOMMODATION_TYPE_COLUMNS.items():
            flags[column] = (confirmed & df["업태구분명"].eq(name)).astype(int)
        totals = flags.groupby("region_code",as_index=False).sum()
        part = reference[["region_code","region"]].merge(totals,on="region_code",how="left",validate="one_to_one")
        if part.accommodation_count.isna().any():
            raise ValueError("기준 지역의 원본 등록 항목이 없습니다. 수집 누락 여부를 확인하세요.")
        part.insert(0,"year",year)
        records.append(part)
    annual = pd.concat(records,ignore_index=True).sort_values(["region_code","year"])
    previous = annual.groupby("region_code").accommodation_count.shift(1)
    annual["accommodation_growth_rate"] = (annual.accommodation_count - previous) / previous.where(previous.ne(0)) * 100
    annual = annual.loc[annual.year.between(start_year,end_year)]
    return annual[[
        "year","region_code","region","accommodation_count","new_accommodation_count",
        "closed_accommodation_count","accommodation_growth_rate","uncertain_accommodation_count",
        *ACCOMMODATION_TYPE_COLUMNS.values(),
    ]].sort_values(["year","region_code"]).reset_index(drop=True)
