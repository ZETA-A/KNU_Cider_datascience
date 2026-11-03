from concurrent.futures import ThreadPoolExecutor
import json

import pandas as pd

from functions.tago_client import items

EXPRESS_SEOUL_NAMES = {'서울경부', '센트럴시티(서울)', '동서울', '상봉', '서울남부'}


def collect_code_tables(client):
    tables = {}
    for service in ['express', 'intercity']:
        saved = client.fetch(service, 'cities', 'all')
        cities = items(saved['response']['response']['body'])
        if not any(c['cityName'] == '서울특별시' for c in cities):
            raise ValueError('도시 코드표에서 서울 확인 실패')
        rows = client.pages(service, 'terminals', 'all')
        frame = pd.DataFrame(rows).fillna('')
        if frame.terminalId.duplicated().any():
            raise ValueError('터미널 ID 중복')
        frame.insert(0, 'service', service)
        frame['is_seoul'] = frame.cityName.eq('서울특별시') if service == 'intercity' else frame.terminalNm.isin(EXPRESS_SEOUL_NAMES | {'김포공항'})
        frame['is_airport'] = frame.terminalNm.str.contains('공항', regex=False)
        frame['role'] = 'origin'
        frame.loc[frame.is_seoul, 'role'] = 'seoul_origin_excluded'
        frame.loc[frame.is_seoul & ~frame.is_airport, 'role'] = 'destination'
        frame.loc[frame.is_airport, 'role'] = 'airport_excluded'
        tables[service] = frame
    return tables


def collect_schedules(client, tables, reference_date, workers):
    tasks = []
    for service, table in tables.items():
        origins = table[table.role.eq('origin')]
        destinations = table[table.role.eq('destination')]
        for origin in origins.to_dict('records'):
            for destination in destinations.to_dict('records'):
                tasks.append((service, origin, destination))
        print(f'[{service}] 출발 {len(origins)} × 서울 도착 {len(destinations)} = {len(origins) * len(destinations)}개 구간')
    records, pairs = [], []

    def fetch(task):
        service, origin, destination = task
        label = origin['terminalId'] + '_' + destination['terminalId']
        params = dict(depTerminalId=origin['terminalId'], arrTerminalId=destination['terminalId'], depPlandTime=reference_date)
        rows = client.pages(service, 'schedules', label, params)
        base = dict(service=service, dep_terminal_id=origin['terminalId'], dep_terminal_name=origin['terminalNm'], dep_province_hint=origin.get('cityName', ''), arr_terminal_id=destination['terminalId'], arr_terminal_name=destination['terminalNm'])
        output = []
        for row in rows:
            required = ['routeId', 'depPlaceNm', 'arrPlaceNm', 'depPlandTime', 'arrPlandTime', 'gradeNm']
            if not all(k in row for k in required):
                raise ValueError('배차 필수 필드 누락')
            if str(row['depPlandTime'])[:8] != reference_date:
                raise ValueError('기준일 외 배차 응답')
            output.append({**base, **row})
        return output, {**base, 'returned_count': len(rows), 'status': 'returned' if rows else 'no_returned_schedule'}

    pool = ThreadPoolExecutor(max_workers=workers)
    try:
        for index, (rows, pair) in enumerate(pool.map(fetch, tasks), 1):
            records.extend(rows)
            pairs.append(pair)
            if index % 250 == 0 or index == len(tasks):
                print(f'[SCHEDULE] {index}/{len(tasks)} 구간, 배차 {len(records)}건', flush=True)
    finally:
        pool.shutdown(wait=True, cancel_futures=True)
    return pd.DataFrame(records), pd.DataFrame(pairs)
