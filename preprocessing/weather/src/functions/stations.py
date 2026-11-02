import json
import re
from pathlib import Path

import pandas as pd
import requests

from functions.geo import distance_km

LIST_URL = 'https://data.kma.go.kr/cmmn/stnGroupPopupAjax.do'
HISTORY_URL = 'https://data.kma.go.kr/tmeta/stn/selectStnListDownload.do'


def collect_station_metadata(raw_dir: Path):
    response = requests.post(LIST_URL, data={'mddlClssCd': 'SFC01', 'serviceSe': 'F00102', 'searchKeyword': '', 'stnGrpSn': '', 'stns': ''}, timeout=60)
    response.raise_for_status()
    payload = response.json()
    stations = payload.get('dataList', [])
    if payload.get('code') != '00' or not stations or len({s['stnId'] for s in stations}) != len(stations):
        raise ValueError('공식 관측소 목록 오류')
    response = requests.post(HISTORY_URL, data={'fileType': 'csv', 'stnIds': ','.join(str(s['stnId']) for s in stations), 'serviceSe': 'F00101', 'pgmNo': '123'}, timeout=60)
    response.raise_for_status()
    if 'csv' not in response.headers.get('Content-Type', ''):
        raise ValueError('관측소 이력 CSV 다운로드 실패')
    raw_dir.mkdir(parents=True, exist_ok=True)
    (raw_dir / 'station_list.json').write_text(json.dumps(payload, ensure_ascii=False), encoding='utf-8')
    (raw_dir / 'station_history.csv').write_bytes(response.content)


def build_stations(raw_dir: Path, code_file: Path, years: tuple[int, ...]):
    from preprocessing.region_code.src.region_lookup import find_region, load_region_lookup
    lookup = load_region_lookup(code_file)
    stations = json.loads((raw_dir / 'station_list.json').read_text())['dataList']
    history = pd.read_csv(raw_dir / 'station_history.csv', encoding='cp949', dtype=str, keep_default_na=False)
    needed = ['지점', '시작일', '종료일', '지점주소', '위도', '경도', '노장해발고도(m)']
    if not set(needed) <= set(history.columns) or not {str(s['stnId']) for s in stations} <= set(history['지점']):
        raise ValueError('관측소 이력 필드·지점 누락')
    for field in ['시작일', '종료일']:
        values = history[field]
        if pd.to_datetime(values[values.ne('')], format='%Y-%m-%d', errors='coerce').isna().any():
            raise ValueError('관측소 운영일 오류')
    legal = pd.read_csv(code_file.parents[1] / 'raw' / 'legal_region_codes.txt', sep='\t', encoding='cp949', dtype=str)
    incheon = {}
    for code, name in zip(legal['법정동코드'], legal['법정동명']):
        parts = name.split()
        if code[:5] in ['28110', '28140', '28260'] and len(parts) == 3:
            incheon.setdefault(parts[2], set()).add(code[:5])

    def resolve(address):
        address = re.sub(r'^\([^)]*\)\s*', '', address)
        address = re.sub(r'([가-힣]+시)([가-힣]+구)', r'\1 \2', address)
        parts = address.split()
        if len(parts) < 2:
            return ''
        hit = find_region(parts[0], parts[1], lookup)
        if hit:
            return hit['region_code']
        if parts[0] == '전남광주통합특별시':
            hits = [find_region(province, parts[1], lookup) for province in ['전라남도', '광주광역시']]
            hits = [hit for hit in hits if hit]
            return hits[0]['region_code'] if len(hits) == 1 else ''
        if parts[0] == '인천광역시' and len(parts) > 2:
            candidates = incheon.get(parts[2], set())
            return next(iter(candidates)) if len(candidates) == 1 else ''
        return ''

    start, end = f'{min(years)}-01-01', f'{max(years)}-12-31'
    rows = []
    for station in stations:
        records = history[history['지점'].eq(str(station['stnId']))]
        active = records[records['시작일'].le(end) & (records['종료일'].eq('') | records['종료일'].ge(start))].copy()
        if active.empty:
            rows.append(dict(station_id=str(station['stnId']), station_name=station['stnNm'], region_code='', stable_location=False, eligible_region_history=False, address='', latitude=None, longitude=None, elevation_m=None, location_changed=False, address_source='not_active'))
            continue
        selected = active.sort_values('시작일').iloc[-1]
        intervals = sorted((max(r['시작일'], start), min(r['종료일'] or end, end)) for _, r in active.iterrows())
        covered = start
        continuous = True
        for a, b in intervals:
            if pd.Timestamp(a) > pd.Timestamp(covered) + pd.Timedelta(days=1):
                continuous = False
            covered = max(covered, b)
        continuous = continuous and intervals[0][0] <= start and covered >= end
        addresses = [str(a) for a in active['지점주소'] if str(a).strip()]
        codes = {resolve(address) for address in addresses} - {''}
        address_source = 'history'
        if not codes:
            same_position = records[records['위도'].eq(selected['위도']) & records['경도'].eq(selected['경도'])]
            addresses = [str(a) for a in same_position['지점주소'] if str(a).strip()]
            codes = {resolve(address) for address in addresses} - {''}
            address_source = 'same_position_history'
        if not codes:
            meta_distance = distance_km(selected['위도'], selected['경도'], station['lati'], station['lngt'])
            if meta_distance <= 1:
                addresses = [station[k] for k in ['govAdr', 'addr'] if station.get(k)]
                codes = {resolve(address) for address in addresses} - {''}
                address_source = 'official_metadata_within_1km'
        code = next(iter(codes)) if len(codes) == 1 else ''
        rows.append(dict(station_id=str(station['stnId']), station_name=station['stnNm'], region_code=code, stable_location=len(active[['위도', '경도']].drop_duplicates()) == 1, eligible_region_history=bool(continuous and code), address=' | '.join(dict.fromkeys(addresses)), latitude=selected['위도'], longitude=selected['경도'], elevation_m=selected['노장해발고도(m)'], location_changed=len(active[['위도', '경도']].drop_duplicates()) > 1, address_source=address_source))
    return pd.DataFrame(rows)
