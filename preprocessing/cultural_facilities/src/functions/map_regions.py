import re
from pathlib import Path

import pandas as pd

from preprocessing.region_code.src.region_lookup import PROVINCE_ALIASES, find_region, load_region_lookup

PROVINCES = {**PROVINCE_ALIASES, '서울시': '서울특별시', '제주도': '제주특별자치도'}
REGION_CORRECTIONS = {
    (2025, '생활문화센터', '돌곶이생활예술문화센터'): ('서울특별시', '광진구', '성북구'),
    (2025, '문예회관', '성수문화복지회관'): ('서울특별시', '성북구', '성동구'),
}


def address_region(address: str, lookup: dict):
    address = re.sub(r'\s+', ' ', address).strip()
    for prefix in sorted(set(PROVINCES) | set(PROVINCES.values()), key=len, reverse=True):
        if not address.startswith(prefix):
            continue
        province = PROVINCES.get(prefix, prefix)
        if province == '세종특별자치시':
            return province, find_region(province, '', lookup)
        tail = address[len(prefix):].strip()
        match = re.match(r'([가-힣]+?[시군구])(?:\s+([가-힣]+?구)(?=\s|$))?', tail)
        if not match:
            return province, None
        city, district = match.groups()
        result = find_region(province, f'{city} {district}', lookup) if district else None
        return province, result or find_region(province, city, lookup)
    return None, None


def map_regions(df: pd.DataFrame, crosswalk_file: Path) -> pd.DataFrame:
    lookup = load_region_lookup(crosswalk_file)
    records = []
    supplemented = corrected = conflicts = 0
    for row in df.to_dict('records'):
        province = str(row['source_province'] or '').strip()
        district = str(row['source_region'] or '').strip()
        district = re.sub(r'\([^)]*\)', '', district).strip()
        address_province, address_match = address_region(row['address'], lookup)
        if not province:
            province = address_province or ''
            supplemented += 1
        result = find_region(province, district, lookup)
        key = (row['year'], row['facility_type'], re.sub(r'\s+', '', row['name']))
        if key in REGION_CORRECTIONS:
            expected_province, expected_region, target_region = REGION_CORRECTIONS[key]
            if (province, district) != (expected_province, expected_region):
                raise ValueError(f'지역 보정 대상의 원본 변경: {key}')
            result = find_region(province, target_region, lookup)
            corrected += 1
        if result is None and address_match:
            if PROVINCES.get(province, province) != address_match['province']:
                raise ValueError(f'시도와 주소 충돌: {row}')
            result = address_match
            supplemented += 1
        if result is None:
            raise ValueError(f'지역 코드 미연결: {row}')
        if address_match and result['region_code'] != address_match['region_code']:
            conflicts += 1
        records.append({**row, **result})
    print(f'[CHECK] 지역 연결 {len(records)}행, 누락·오타 보완 {supplemented}건, 공식 확인 보정 {corrected}건')
    print(f'[CHECK] 시군구·주소 불일치 {conflicts}건: 원본 시군구 우선')
    return pd.DataFrame(records)
