import pandas as pd


def validate_data(df: pd.DataFrame, annual: pd.DataFrame, reference: pd.DataFrame) -> None:
    if annual.empty or annual.duplicated(["year", "region_code"]).any():
        raise ValueError("연간 결과가 비었거나 지역 코드가 중복됩니다.")
    if not annual["region_code"].str.fullmatch(r"[0-9]{5}").all():
        raise ValueError("시군구 코드가 5자리 문자열이 아닙니다.")
    if annual["region"].str.contains(r"시\s+.+구$").any():
        raise ValueError("일반구가 상위 시로 합산되지 않았습니다.")
    checked = annual.merge(
        reference[["region_code", "region"]], on=["region_code", "region"],
        how="left", indicator=True, validate="many_to_one",
    )
    if not checked["_merge"].eq("both").all():
        raise ValueError("기준 시군구 체계 밖의 코드가 결과에 포함되었습니다.")
    if df["region_reference_date"].nunique() != 1:
        raise ValueError("지역 기준일이 혼합되었습니다.")
    for year, source in df.groupby("year"):
        part = annual.loc[annual["year"].eq(year)]
        matched = source["region_code"].ne("").sum()
        if part["planned_festival_count"].sum() != matched:
            raise ValueError(f"{year}년 지역 연결 건수와 집계 합계가 다릅니다.")
        print(
            f"[CHECK] {year}: {len(part)}개 지역, {matched:,}건 집계, "
            f"{len(source) - matched}건 지역 미확인"
        )
