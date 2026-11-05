from concurrent.futures import ThreadPoolExecutor
import json

import pandas as pd

from functions.heritage_client import fields, parse_xml

KEYS = ['ccbaKdcd', 'ccbaCtcd', 'ccbaAsno']


def identity(row):
    return '_'.join(row[key] for key in KEYS)


def collect_lists(client, page_size):
    rows, page, expected = [], 1, None
    while True:
        _, root = client.cached('list', f'{page:04}', dict(pageUnit=page_size, pageIndex=page))
        count = int(root.findtext('totalCnt'))
        if expected is not None and count != expected:
            raise ValueError('수집 중 전체 건수 변경. 별도 raw 폴더로 재수집하세요.')
        expected = count
        if int(root.findtext('pageIndex')) != page:
            raise ValueError('목록 페이지 번호 불일치')
        batch = [fields(item) for item in root.findall('item')]
        rows.extend(batch)
        print(f'[LIST] {len(rows)}/{expected}', flush=True)
        if len(rows) == expected:
            break
        if not batch or len(rows) > expected:
            raise ValueError('전체 건수와 수집 건수 불일치')
        page += 1
    result = pd.DataFrame(rows)
    if result[KEYS].eq('').any().any() or result.duplicated(KEYS).any():
        raise ValueError('유산 조회 키 누락·중복')
    if not result.ccbaCncl.isin(['Y', 'N', '']).all():
        raise ValueError('알 수 없는 지정해제 여부')
    return result


def collect_details(client, listings, workers):
    path = client.raw_dir / 'details.jsonl'
    saved = {}
    if path.exists():
        lines = path.read_text().splitlines()
        for line in lines:
            entry = json.loads(line)
            key = identity(entry['params'])
            if key in saved:
                raise ValueError('상세 캐시 키 중복')
            saved[key] = entry
    todo = [row for row in listings.to_dict('records') if identity(row) not in saved]

    def fetch(row):
        entry, root = client.request('detail', {key: row[key] for key in KEYS})
        validate_detail(entry, root)
        return entry

    with path.open('a', encoding='utf-8') as output:
        pool = ThreadPoolExecutor(max_workers=workers)
        try:
            for start in range(0, len(todo), 100):
                for entry in pool.map(fetch, todo[start:start + 100]):
                    output.write(json.dumps(entry, ensure_ascii=False) + '\n')
                    output.flush()
                    saved[identity(entry['params'])] = entry
                print(f'[DETAIL] {len(saved)}/{len(listings)}', flush=True)
        finally:
            pool.shutdown(wait=True, cancel_futures=True)
    rows = []
    for row in listings.to_dict('records'):
        entry = saved[identity(row)]
        root = parse_xml(entry['xml'])
        validate_detail(entry, root)
        detail = fields(root.find('item'))
        rows.append({**row, **{key: value for key, value in detail.items() if value != ''}, 'list_province': row['ccbaCtcdNm'], 'list_region': row['ccsiName'], 'list_cancellation': row['ccbaCncl'], 'detail_status': 'empty_item' if not detail.get('ccbaMnm1') else 'available', 'collected_at': entry['collected_at']})
    return pd.DataFrame(rows)


def validate_detail(entry, root):
    if root.find('item') is None:
        raise ValueError('상세 유산 응답 누락')
    if any(root.findtext(key) != entry['params'][key] for key in KEYS):
        raise ValueError('상세 응답과 요청 유산 키 불일치')
    item = root.find('item')
    if item.find('ccbaAsdt') is None or item.find('ccbaCncl') is None or item.find('ccbaCndt') is None:
        raise ValueError('상세 지정·해제 필드 누락')
