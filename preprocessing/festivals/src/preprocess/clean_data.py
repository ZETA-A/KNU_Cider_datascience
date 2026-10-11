import pandas as pd

PROVINCES = {
    "서울": "서울특별시", "부산": "부산광역시", "대구": "대구광역시",
    "인천": "인천광역시", "광주": "광주광역시", "대전": "대전광역시",
    "울산": "울산광역시", "세종": "세종특별자치시", "경기": "경기도",
    "강원": "강원특별자치도", "강원도": "강원특별자치도",
    "충북": "충청북도", "충남": "충청남도",
    "전북": "전북특별자치도", "전라북도": "전북특별자치도",
    "전남": "전라남도", "경북": "경상북도", "경남": "경상남도",
    "제주": "제주특별자치도",
}
EMPTY_VALUES = {"", "-", "해당없음", "없음", "미정"}


def clean_data(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        raise ValueError("축제 원본이 비어 있습니다.")
    df = df.copy()
    for column in ["source_province", "source_region", "venue_province", "venue_region", "festival_name"]:
        df[column] = df[column].str.replace(r"\s+", " ", regex=True).str.strip()
    for column in ["source_province", "venue_province"]:
        df[column] = df[column].replace(PROVINCES)
    if df["festival_name"].eq("").any():
        raise ValueError("축제명 누락이 있습니다.")
    return df
