import re
from pathlib import Path

import requests

import pandas as pd


def build_region_points(raw_dir, code_dir, reference):
    from preprocessing.region_code.src.region_lookup import find_region, load_region_lookup
    lookup = load_region_lookup(code_dir / 'region_crosswalk.csv')
    source = pd.read_csv(raw_dir / 'region_coordinate_source.csv', dtype=str, keep_default_na=False)
    fields = ['행정구역코드', '1단계', '2단계', '3단계', '경도(초/100)', '위도(초/100)']
    if not set(fields) <= set(source.columns):
        raise ValueError('공식 지역 좌표 필드 변경')
    source = source.loc[~source['1단계'].eq('이어도')].copy()
    source['longitude'] = pd.to_numeric(source['경도(초/100)'], errors='raise')
    source['latitude'] = pd.to_numeric(source['위도(초/100)'], errors='raise')
    if not source.longitude.between(120, 135).all() or not source.latitude.between(30, 45).all():
        raise ValueError('지역 좌표 범위 오류')
    points = {}
    general_districts = {}
    for _, row in source.iterrows():
        if row['3단계'] or not row['2단계']:
            continue
        province, district = row['1단계'], re.sub(r'([가-힣]+시)([가-힣]+구)', r'\1 \2', row['2단계'])
        matched = find_region(province, district, lookup) or find_region(province, district.split()[0], lookup)
        if province == '세종특별자치시':
            matched = find_region(province, '', lookup)
        if not matched and province == '전남광주통합특별시':
            hits = [find_region(p, district, lookup) for p in ['전라남도', '광주광역시']]
            hits = [hit for hit in hits if hit]
            matched = hits[0] if len(hits) == 1 else None
        if matched and district != matched['region']:
            general_districts.setdefault(matched['region_code'], []).append((row.latitude, row.longitude))
        if matched and (district == matched['region'] or province == '세종특별자치시'):
            if matched['region_code'] in points:
                raise ValueError(f'지역 대표 좌표 중복: {matched["region_code"]} {province} {district} {row["행정구역코드"]}')
            points[matched['region_code']] = dict(region_code=matched['region_code'], latitude=row.latitude, longitude=row.longitude, point_method='kma_reference_coordinate')
    for code, positions in general_districts.items():
        if code not in points:
            points[code] = dict(region_code=code, latitude=sum(p[0] for p in positions) / len(positions), longitude=sum(p[1] for p in positions) / len(positions), point_method=f'general_district_coordinate_mean_{len(positions)}')
    legal = pd.read_csv(code_dir.parent / 'raw' / 'legal_region_codes.txt', sep='\t', encoding='cp949', dtype=str)
    old_dongs = {}
    for code, name in zip(legal['법정동코드'], legal['법정동명']):
        parts = name.split()
        if code[:5] in ['28110', '28140', '28260'] and len(parts) == 3:
            old_dongs.setdefault(parts[2], set()).add(code[:5])
    neighborhoods = {}
    for _, row in source[source['1단계'].eq('인천광역시') & source['3단계'].ne('')].iterrows():
        name = re.sub(r'[0-9]', '', row['3단계'])
        candidates = old_dongs.get(name, set())
        if len(candidates) == 1:
            code = next(iter(candidates))
            neighborhoods.setdefault(code, []).append((row.latitude, row.longitude))
    for code, positions in neighborhoods.items():
        if code not in points:
            points[code] = dict(region_code=code, latitude=sum(p[0] for p in positions) / len(positions), longitude=sum(p[1] for p in positions) / len(positions), point_method=f'former_district_neighborhood_mean_{len(positions)}')
    result = reference[['region_code']].merge(pd.DataFrame(points.values()), on='region_code', how='left', validate='one_to_one')
    if result.latitude.isna().any():
        raise ValueError(f'지역 좌표 미연결: {result.loc[result.latitude.isna(), "region_code"].tolist()}')
    return result


def collect_region_coordinates(raw_dir: Path):
    url = 'https://apihub.kma.go.kr/getAttachFile.do'
    filename = '동네예보지점좌표(위경도)_260701.xlsx'
    response = requests.get(url, params={'fileName': filename}, timeout=60)
    response.raise_for_status()
    if not response.content.startswith(b'PK'):
        raise ValueError('공식 지역 좌표 XLSX 다운로드 실패')
    raw_dir.mkdir(parents=True, exist_ok=True)
    path = raw_dir / 'region_coordinate_source.xlsx'
    path.write_bytes(response.content)
    frame = pd.read_excel(path, dtype=str, keep_default_na=False).iloc[:, :16]
    frame.to_csv(raw_dir / 'region_coordinate_source.csv', index=False, encoding='utf-8-sig')
