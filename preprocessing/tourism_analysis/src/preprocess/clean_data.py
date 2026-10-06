import numpy as np
import pandas as pd


def clean_data(df: pd.DataFrame) -> pd.DataFrame:
    required_columns = [
        "baseYmd",
        "signguCode",
        "signguNm",
        "daywkDivNm",
        "touDivCd",
        "touNum",
    ]
    missing_columns = sorted(set(required_columns) - set(df.columns))

    if missing_columns:
        raise ValueError(f"필수 컬럼이 없습니다: {missing_columns}")

    if df.empty:
        raise ValueError("원본 데이터가 비어 있습니다.")

    df = df.copy()

    for column in ["signguCode", "signguNm", "daywkDivNm", "touDivCd"]:
        df[column] = df[column].astype("string").str.strip()

        if df[column].isna().any() or df[column].eq("").any():
            raise ValueError(f"{column}에 결측치가 존재합니다.")

    if not df["touDivCd"].isin(["1", "2", "3"]).all():
        raise ValueError("방문객 유형 코드가 1, 2, 3 이외의 값을 포함합니다.")

    df["touNum"] = pd.to_numeric(df["touNum"], errors="coerce")

    if not np.isfinite(df["touNum"]).all() or df["touNum"].lt(0).any():
        raise ValueError("방문객 수에 결측치, 잘못된 숫자 또는 음수가 존재합니다.")

    dates = df["baseYmd"].astype("string")
    df["baseYmd"] = pd.to_datetime(
        dates.where(dates.str.fullmatch(r"[0-9]{8}", na=False)),
        format="%Y%m%d",
        errors="coerce",
    )

    if df["baseYmd"].isna().any():
        raise ValueError("날짜에 결측치 또는 잘못된 날짜가 존재합니다.")

    if df.duplicated(["baseYmd", "signguCode", "touDivCd"]).any():
        raise ValueError("날짜 + 지역 + 방문객 유형 기준 중복 데이터가 존재합니다.")

    return df
