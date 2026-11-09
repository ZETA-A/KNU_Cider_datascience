import re
from pathlib import Path

import pandas as pd

from preprocessing.region_code.src.region_lookup import (
    PROVINCE_ALIASES,
    find_region,
    load_region_lookup,
)

PROVINCES = {
    **PROVINCE_ALIASES,
    "서울시": "서울특별시", "부산시": "부산광역시", "대구시": "대구광역시",
    "인천시": "인천광역시", "광주시": "광주광역시", "대전시": "대전광역시",
    "울산시": "울산광역시", "세종시": "세종특별자치시", "제주도": "제주특별자치도",
}
# 주소에 시도가 없는 역: 운영기관으로 시도 보완 (경산시만 경북)
OPERATOR_PROVINCE = {"구리도시공사": "경기도", "대구교통공사": "대구광역시"}
OPERATOR_REGION = {"구리도시공사": "구리시"}

# 원본 오타·구 개명 보정
NAME_FIX = {"춘춘시": "춘천시", "시승시": "시흥시"}
REGION_RENAME = {("인천광역시", "남구"): "미추홀구"}


def normalize(province: str, name: str) -> str:
    name = NAME_FIX.get(name, name)
    return REGION_RENAME.get((province, name), name)


def match_region(province: str, tokens: list, lookup: dict):
    if len(tokens) >= 2:
        result = find_region(province, normalize(province, f"{tokens[0]} {tokens[1]}"), lookup)
        if result:
            return result
    first = tokens[0] if tokens else ""
    for candidate in (first, first + "시", first + "군"):
        result = find_region(province, normalize(province, candidate), lookup)
        if result:
            return result
    return None


def parse_region(address: str, operator: str, lookup: dict):
    tokens = address.split()
    head = tokens[0] if tokens else ""

    if head in PROVINCES or head in set(PROVINCES.values()):
        return match_region(PROVINCES.get(head, head), tokens[1:], lookup)

    province = OPERATOR_PROVINCE.get(operator)
    if province is None:
        return None
    if operator in OPERATOR_REGION:
        return find_region(province, OPERATOR_REGION[operator], lookup)

    match = re.match(r"([가-힣]+?[시군구])", head)
    sigungu = match.group(1) if match else head
    if sigungu == "경산시":
        province = "경상북도"
    return find_region(province, sigungu, lookup)


def map_regions(df: pd.DataFrame, crosswalk_file: Path) -> pd.DataFrame:
    lookup = load_region_lookup(crosswalk_file)

    records = []
    for row in df.to_dict("records"):
        result = parse_region(row["address"], row["operator"], lookup)
        if result is None:
            raise ValueError(
                f"지역 미연결: {row['station']} | {row['address']} | {row['operator']}"
            )
        records.append({**row, **result})

    print(f"[CHECK] 지역 연결 {len(records)}행")
    return pd.DataFrame(records)
