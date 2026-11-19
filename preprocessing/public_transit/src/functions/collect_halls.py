import re
import math

import pandas as pd


def normalized(name):
    return re.sub(r'[\s·ㆍ()]', '', name)


def collect_halls(client, reference, crosswalk_file):
    from preprocessing.region_code.src.region_lookup import find_region, load_region_lookup
    lookup = load_region_lookup(crosswalk_file)

    def region_of(address):
        parts = address.split()
        if len(parts) < 2:
            return None
        province, district = parts[:2]
        if province in ['전남광주', '전남광주통합특별시']:
            province = '광주광역시' if district in ['동구', '서구', '남구', '북구', '광산구'] else '전라남도'
        if province in ['인천', '인천광역시'] and district == '서해구':
            district = '서구'
        return find_region(province, district, lookup)

    origin_response = client.fetch('places', 'origin_seoul', {'query': '서울특별시청', 'size': 15, 'page': 1})
    origin_candidates = [p for p in origin_response['response'].get('documents', []) if p.get('place_name') == '서울특별시청']
    if len(origin_candidates) != 1:
        raise ValueError('서울시청 본청 후보를 유일하게 확인할 수 없습니다.')
    origin = origin_candidates[0]
    rows = []
    for region in reference.itertuples():
        query = f'{region.province} {region.region}청'
        saved = client.fetch('places', region.region_code, {'query': query, 'size': 15, 'page': 1})
        payload = saved['response']
        if not isinstance(payload.get('documents'), list) or 'meta' not in payload:
            raise ValueError('장소 검색 필드 변경')
        candidates = []
        expected = region.region + '청'
        names = {normalized(expected), normalized(region.province + expected)}
        if region.region == '세종특별자치시':
            names.update(['세종시청', '세종특별자치시청'])
        if region.province == '광주광역시':
            names.add('전남광주통합특별시' + expected)
        if region.region_code == '28260':
            names.add('서해구청')
        for place in payload['documents']:
            name = place.get('place_name', '')
            address = place.get('road_address_name') or place.get('address_name', '')
            linked = region_of(address)
            category = place.get('category_name', '').split(' > ')[-1]
            valid_names = names | {n + suffix for n in names for suffix in ['본관', '본관동', '본청', '제1청사', '1청사', '임시청사', '용신빌딩임시청사']}
            accepted = normalized(name) in valid_names and category in ['시청', '군청', '구청', '특별시청']
            if linked and linked['region_code'] == region.region_code and accepted:
                candidates.append(place)
        row = dict(region_code=region.region_code, province=region.province, region=region.region, hall_name=None, latitude=None, longitude=None, place_id=None, coordinate_status='not_found', source='Kakao Local', coordinate_collected_at=saved['collected_at'])
        candidates = {p['id']: p for p in candidates}
        if len(candidates) == 1:
            place = next(iter(candidates.values()))
            lat, lon = float(place['y']), float(place['x'])
            if not (math.isfinite(lat) and math.isfinite(lon) and 33 <= lat <= 39 and 124 <= lon <= 132):
                raise ValueError(f'{region.region_code}: 청사 좌표 범위 오류')
            row.update(hall_name=place['place_name'], latitude=place['y'], longitude=place['x'], place_id=place['id'], coordinate_status='matched')
        elif candidates:
            row['coordinate_status'] = 'ambiguous'
        rows.append(row)
        print(f'[HALL] {region.region_code} {region.region}: {row["coordinate_status"]}')
    return origin, pd.DataFrame(rows)
