import pandas as pd


def build_reference(dates: pd.DataFrame, reference_date: str):
    if dates.empty or dates.legal_code.duplicated().any():
        raise ValueError("날짜 자료 누락·중복")
    if not dates.legal_code.str.fullmatch(r"[0-9]{5}00000").all():
        raise ValueError("시군구 법정코드 형식 오류")
    for column in ["created_at", "abolished_at"]:
        nonempty = dates[column].ne("")
        parsed = pd.to_datetime(dates.loc[nonempty, column], format="%Y%m%d", errors="coerce")
        if parsed.isna().any() or not dates.loc[nonempty, column].str.fullmatch(r"[0-9]{8}").all():
            raise ValueError("공식 코드 날짜 오류")
    active = (
        (dates.created_at.eq("") | dates.created_at.le(reference_date))
        & (dates.abolished_at.eq("") | dates.abolished_at.gt(reference_date))
        & ~(dates.status.eq("폐지") & dates.abolished_at.eq(""))
    )
    rows = []
    for row in dates.loc[active].itertuples():
        parts = row.name.split()
        if row.name == "세종특별자치시":
            parts = [row.name, row.name]
        if len(parts) not in [2, 3]:
            raise ValueError("시군구명 형식 변경")
        rows.append(dict(
            source_region_code=row.legal_code[:5], province=parts[0],
            source_region=" ".join(parts[1:]), region=parts[1], reference_date=reference_date,
        ))
    crosswalk = pd.DataFrame(rows)
    reference = crosswalk.loc[crosswalk.source_region.eq(crosswalk.region)].copy()
    reference = reference.rename(columns={"source_region_code":"region_code"})[
        ["region_code", "province", "region", "reference_date"]
    ].sort_values("region_code").reset_index(drop=True)
    crosswalk = crosswalk.merge(
        reference[["province", "region", "region_code"]], on=["province", "region"],
        how="left", validate="many_to_one",
    )
    if crosswalk.region_code.isna().any():
        raise ValueError("일반구 상위 시 연결 누락")
    crosswalk = crosswalk[[
        "source_region_code", "province", "source_region", "region_code", "region", "reference_date",
    ]].sort_values("source_region_code").reset_index(drop=True)
    if reference.region_code.duplicated().any() or reference.duplicated(["province","region"]).any():
        raise ValueError("기준 코드표 중복")
    print(f"[CHECK] {reference_date}: 기준 지역 {len(reference)}개, 일반구 포함 {len(crosswalk)}개")
    return reference, crosswalk
