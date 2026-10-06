import pandas as pd

CODE_COLUMNS = ["lclsSystm1Cd", "lclsSystm2Cd", "lclsSystm3Cd"]
NAME_COLUMNS = ["lclsSystm1Nm", "lclsSystm2Nm", "lclsSystm3Nm"]
RESOURCE_CODES = ["lclsSystm1", "lclsSystm2", "lclsSystm3"]
TYPES = ["nature", "culture", "history", "leisure", "shopping"]


def create_classification(codes: pd.DataFrame) -> pd.DataFrame:
    if not set(CODE_COLUMNS + NAME_COLUMNS).issubset(codes.columns):
        raise ValueError("분류코드표의 필드가 명세와 다릅니다.")
    result = codes[CODE_COLUMNS + NAME_COLUMNS].drop_duplicates().copy()
    if result.duplicated(CODE_COLUMNS).any():
        raise ValueError("분류코드별 명칭이 충돌합니다.")

    major_types = {
        "자연관광": "nature", "문화관광": "culture", "역사관광": "history",
        "레저스포츠": "leisure", "체험관광": "leisure", "쇼핑": "shopping",
        "숙박": "excluded", "음식": "excluded", "축제/공연/행사": "excluded",
        "추천코스": "unclassified",
    }
    result["analysis_type"] = result["lclsSystm1Nm"].map(major_types).fillna("unclassified")
    result["reason"] = "공식 코드표 대분류: " + result["lclsSystm1Nm"]

    for index, row in result.iterrows():
        middle = row["lclsSystm2Nm"]
        small = row["lclsSystm3Nm"]
        if middle in ["전통체험", "공예체험", "산사체험"] or small in ["전통/향토산업", "문화콘텐츠산업"]:
            result.loc[index, ["analysis_type", "reason"]] = ["culture", "문화적 체험 기능"]
        if small == "근대산업유산":
            result.loc[index, ["analysis_type", "reason"]] = ["history", "근대 산업의 역사유산"]
        if middle == "레저스포츠시설" or small in ["테마파크", "워터파크", "둘레길", "카지노"]:
            result.loc[index, ["analysis_type", "reason"]] = ["leisure", "스포츠·놀이·걷기 활동"]
        if middle == "교통시설" or small in ["리조트", "연회장", "어학당", "학교"]:
            result.loc[index, ["analysis_type", "reason"]] = ["unclassified", "관광자원 기능 개별 검토 필요"]

    return result


def classify_resources(df: pd.DataFrame, classification: pd.DataFrame) -> pd.DataFrame:
    table = classification.rename(columns=dict(zip(CODE_COLUMNS, RESOURCE_CODES)))
    result = df.merge(
        table[RESOURCE_CODES + ["analysis_type", "reason"]],
        on=RESOURCE_CODES,
        how="left",
        validate="many_to_one",
    )
    result["analysis_type"] = result["analysis_type"].fillna("unclassified")
    result["reason"] = result["reason"].fillna("분류코드 누락 또는 코드표에 없음")

    excluded = result["contenttypeid"].isin(["15", "32", "39"])
    result.loc[excluded, ["analysis_type", "reason"]] = ["excluded", "축제·숙박·음식점 제외"]
    courses = result["contenttypeid"].eq("25")
    result.loc[courses, ["analysis_type", "reason"]] = ["unclassified", "여행코스는 개별 자원과 구별"]
    return result
