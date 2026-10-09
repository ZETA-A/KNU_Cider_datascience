import re
from pathlib import Path
import pandas as pd

from preprocessing.region_code.src.region_lookup import find_region, load_region_lookup, PROVINCE_ALIASES


def map_regions(df: pd.DataFrame, code_dir: Path, issue_file: Path) -> pd.DataFrame:
    lookup = load_region_lookup(code_dir / 'processed' / 'region_crosswalk.csv')
    aliases = {**PROVINCE_ALIASES, '서울시': '서울특별시', '제주도': '제주특별자치도'}
    districts = {}
    for province, district in lookup:
        if ' ' not in district:
            districts.setdefault(district, set()).add(province)
    legal = pd.read_csv(code_dir / 'raw' / 'legal_region_codes.txt', sep='\t', encoding='cp949', dtype=str)
    dong_codes = {}
    for code, name in zip(legal['법정동코드'], legal['법정동명']):
        parts = name.split()
        if code[:5] in ['28110', '28140', '28260'] and len(parts) == 3:
            dong_codes.setdefault(parts[2], set()).add(code[:5])
    predecessors = {}
    for name in legal['법정동명']:
        parts = name.split()
        if len(parts) == 3 and parts[0] == '인천광역시':
            candidates = dong_codes.get(parts[2], set())
            if len(candidates) == 1:
                predecessors.setdefault(parts[1], set()).update(candidates)
    dong_pattern = re.compile(r'(?<![가-힣])(' + '|'.join(sorted(dong_codes, key=len, reverse=True)) + r')(?![가-힣])')
    prefixes = sorted(set(aliases) | set(aliases.values()) | {'전남광주통합특별시'}, key=len, reverse=True)

    def resolve(address):
        address = re.sub(r'\s+', ' ', address).strip()
        province = next((p for p in prefixes if address.startswith(p)), None)
        if not province:
            return ''
        tail = address[len(province):].strip()
        match = re.match(r'([가-힣]+?[시군구])(?=\s|[0-9]|$)', tail)
        if aliases.get(province, province) == '세종특별자치시':
            return '36110'
        if not match:
            return ''
        district = match[1]
        if province == '전남광주통합특별시':
            candidates = districts.get(district, set()) & {'전라남도', '광주광역시'}
            if len(candidates) != 1:
                return ''
            province = next(iter(candidates))
        hit = find_region(aliases.get(province, province), district, lookup)
        if hit:
            return hit['region_code']
        if province == '인천광역시':
            found = {code for dong in dong_pattern.findall(address) for code in dong_codes[dong]}
            found &= predecessors.get(district, set())
            if len(found) == 1:
                return next(iter(found))
        return ''

    addresses = pd.unique(pd.concat([df['도로명주소'], df['지번주소']], ignore_index=True))
    address_codes = {address: resolve(address) for address in addresses}
    road = df['도로명주소'].map(address_codes)
    land = df['지번주소'].map(address_codes)
    df['region_code'] = land.where(land.ne(''), road)
    missing = df.region_code.eq('')
    if missing.any():
        df.loc[missing].to_csv(issue_file, index=False, encoding='utf-8-sig')
        raise ValueError(f'지역 미연결 {missing.sum()}건: {issue_file}')
    print(f'[CHECK] 지역 연결 {len(df):,}건; 7자리 개방자치단체코드는 원본에 보존')
    return df
