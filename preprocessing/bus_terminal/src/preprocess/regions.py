import re
from collections import Counter
from pathlib import Path

import pandas as pd

SIDO_BY_PREFIX = {
    "11": "서울", "26": "부산", "27": "대구", "28": "인천", "29": "광주",
    "30": "대전", "31": "울산", "36": "세종", "41": "경기", "42": "강원",
    "43": "충북", "44": "충남", "45": "전북", "46": "전남", "47": "경북",
    "48": "경남", "50": "제주", "51": "강원", "52": "전북",
}

SIDO_ALIAS = {
    "서울특별시": "서울", "부산광역시": "부산", "대구광역시": "대구",
    "인천광역시": "인천", "광주광역시": "광주", "대전광역시": "대전",
    "울산광역시": "울산", "세종특별자치시": "세종", "경기도": "경기",
    "강원도": "강원", "강원특별자치도": "강원", "충청북도": "충북",
    "충청남도": "충남", "전라북도": "전북", "전북특별자치도": "전북",
    "전라남도": "전남", "경상북도": "경북", "경상남도": "경남",
    "제주특별자치도": "제주",
}

GWANGJU_GU = {"동구", "서구", "남구", "북구", "광산구"}

ADHOC_REGION = {"인천공항": "28110", "연무": "44230"}


def load_regions(path: Path):
    codes = pd.read_csv(path, dtype=str, keep_default_na=False)
    if not {"region_code", "region"}.issubset(codes.columns):
        raise ValueError("지역표 필드가 누락되었습니다.")

    regions = list(codes[["region_code", "region"]].itertuples(index=False, name=None))
    code_to_name = dict(regions)
    name_to_code = {name: code for code, name in regions}
    sido_name_to_code = {
        (SIDO_BY_PREFIX[code[:2]], name): code
        for code, name in regions
        if code[:2] in SIDO_BY_PREFIX
    }
    return regions, code_to_name, name_to_code, sido_name_to_code


def canon_sido(sido_name: str, sigungu_name: str):
    if sido_name == "전남광주통합특별시":
        return "광주" if sigungu_name in GWANGJU_GU else "전남"
    return SIDO_ALIAS.get((sido_name or "").strip())


def clean_name(name: str) -> str:
    name = re.sub(r"[()]", " ", name).replace("·", "")
    return re.sub(r"\s+", " ", name).strip()


def build_stems(regions):
    count, first = Counter(), {}
    for code, name in regions:
        stem = re.sub(r"(특별자치시|특별자치도|특별시|광역시|시|군|구)$", "", name)
        count[stem] += 1
        first.setdefault(stem, code)
    return {stem: first[stem] for stem, n in count.items() if n == 1 and len(stem) >= 2}


def correct_by_name(cleaned, stems, code_to_name):
    for keyword, code in ADHOC_REGION.items():
        if keyword in cleaned and code in code_to_name:
            return code

    best = None
    for stem, code in stems.items():
        if stem in cleaned and (best is None or len(stem) > len(best[0])):
            best = (stem, code)
    return best[1] if best else None
