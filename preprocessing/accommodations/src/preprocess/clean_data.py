import pandas as pd


def clean_data(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty or df["관리번호"].eq("").any() or df["관리번호"].duplicated().any():
        raise ValueError("빈 원본 또는 관리번호 누락·중복")
    df = df.copy()
    for column in ["인허가일자", "폐업일자", "영업상태명", "도로명주소", "지번주소", "업태구분명"]:
        df[column] = df[column].str.strip()
    if not df["영업상태명"].isin(["영업/정상", "폐업"]).all():
        raise ValueError("확인하지 않은 영업상태가 추가되었습니다.")
    issues = pd.Series("", index=df.index)
    for column, target in [("인허가일자", "permit_date"), ("폐업일자", "closure_date")]:
        text = df[column]
        valid = text.str.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}") & text.ne("1900-01-01")
        df[target] = pd.to_datetime(text.where(valid), format="%Y-%m-%d", errors="coerce")
        bad = df[target].isna() & (text.ne("") | (column == "인허가일자"))
        issues.loc[bad] += column + " 오류;"
    reversed_dates = df["closure_date"].lt(df["permit_date"])
    if reversed_dates.any():
        raise ValueError("폐업일이 인허가일보다 빠릅니다.")
    missing_closure = df["영업상태명"].eq("폐업") & df["closure_date"].isna()
    issues.loc[missing_closure] += "폐업일 미확인;"
    if (df["영업상태명"].eq("영업/정상") & df["closure_date"].notna()).any():
        raise ValueError("영업상태와 폐업일이 충돌합니다.")
    df["date_issue"] = issues
    print(f"[CHECK] 날짜 검토 대상: {issues.ne('').sum()}건")
    return df
