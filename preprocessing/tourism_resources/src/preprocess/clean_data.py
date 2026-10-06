import pandas as pd


def clean_data(df: pd.DataFrame):
    required = [
        "contentid", "contenttypeid", "lDongRegnCd", "lDongSignguCd",
        "lclsSystm1", "lclsSystm2", "lclsSystm3",
    ]
    if not set(required).issubset(df.columns):
        raise ValueError("필수 컬럼이 없습니다.")
    if df.empty or df["contentid"].eq("").any():
        raise ValueError("원본이 비어 있거나 콘텐츠 ID가 누락되었습니다.")

    duplicates = df.loc[df.duplicated("contentid", keep=False)].copy()
    for _, group in duplicates.groupby("contentid"):
        if len(group[required].drop_duplicates()) != 1:
            raise ValueError("같은 콘텐츠 ID의 지역·분류·타입이 충돌합니다.")

    result = df.drop_duplicates("contentid").copy()
    print(f"[FILTER] 콘텐츠 ID 중복 제거: {len(df) - len(result)}개")
    return result, duplicates
