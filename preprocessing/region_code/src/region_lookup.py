import re
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
REGION_FILE = BASE_DIR / "data" / "processed" / "region_codes.csv"
CROSSWALK_FILE = BASE_DIR / "data" / "processed" / "region_crosswalk.csv"
PROVINCE_ALIASES = {
    "서울":"서울특별시", "부산":"부산광역시", "대구":"대구광역시",
    "인천":"인천광역시", "광주":"광주광역시", "대전":"대전광역시",
    "울산":"울산광역시", "세종":"세종특별자치시", "경기":"경기도",
    "강원":"강원특별자치도", "강원도":"강원특별자치도",
    "충북":"충청북도", "충남":"충청남도", "전북":"전북특별자치도",
    "전라북도":"전북특별자치도", "전남":"전라남도",
    "경북":"경상북도", "경남":"경상남도", "제주":"제주특별자치도",
}


def load_region_lookup(crosswalk_file: Path = CROSSWALK_FILE):
    df = pd.read_csv(crosswalk_file, dtype=str, keep_default_na=False)
    if df.duplicated(["province","source_region"]).any():
        raise ValueError("동일 지역명에 여러 코드가 연결됩니다.")
    if not df.region_code.str.fullmatch(r"[0-9]{5}").all():
        raise ValueError("시군구 코드 형식 오류")
    return {(r.province,r.source_region):(r.region_code,r.region) for r in df.itertuples()}


def find_region(province: str, region: str, lookup: dict):
    if not isinstance(province,str) or not isinstance(region,str):
        return None
    province = PROVINCE_ALIASES.get(province.strip(),province.strip())
    region = re.sub(r"\s+", " ",region).strip()
    if province == "세종특별자치시":
        region = province
    if province == "경상북도" and region == "군위군":
        province = "대구광역시"
    result = lookup.get((province,region))
    return dict(region_code=result[0],province=province,region=result[1]) if result else None


def link_regions(df: pd.DataFrame, province_column: str, region_column: str, require_complete: bool = True):
    lookup = load_region_lookup()
    matches = [find_region(province,region,lookup) for province,region in zip(df[province_column],df[region_column])]
    result = df.copy()
    result["region_code"] = [match["region_code"] if match else pd.NA for match in matches]
    result["matched_region"] = [match["region"] if match else pd.NA for match in matches]
    if require_complete and result.region_code.isna().any():
        raise ValueError(f"지역 코드 미확인 {result.region_code.isna().sum()}건. 시도·시군구명을 검토하세요.")
    return result
