import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote

import requests

API_URL = 'https://apis.data.go.kr/1360000/AsosDalyInfoService/getWthrDataList'


def read_service_key(env_file: Path):
    if not env_file.exists():
        raise FileNotFoundError(f'{env_file}에 SERVICE_KEY를 설정하세요. 키는 출력하지 않습니다.')
    for line in env_file.read_text().splitlines():
        if '=' in line and not line.lstrip().startswith('#'):
            name, value = line.split('=', 1)
            if name.strip() == 'SERVICE_KEY' and value.strip():
                return unquote(value.strip().strip(chr(34)).strip(chr(39)))
    raise ValueError('SERVICE_KEY 설정 누락')


def request_page(key: str, station_id: str, year: int, page: int, rows=366):
    params = dict(serviceKey=key, dataType='JSON', dataCd='ASOS', dateCd='DAY', startDt=f'{year}0101', endDt=f'{year}1231', stnIds=station_id, numOfRows=rows, pageNo=page)
    for attempt in range(3):
        try:
            response = requests.get(API_URL, params=params, timeout=60)
        except requests.RequestException:
            if attempt < 2:
                time.sleep(2)
                continue
            raise RuntimeError('ASOS 네트워크 오류. 인증키 보호를 위해 요청 URL은 출력하지 않습니다.') from None
        if response.status_code in [401, 403]:
            raise RuntimeError(f'ASOS HTTP {response.status_code}: 서비스 활용승인·접근 권한을 확인하세요.')
        if response.status_code != 200:
            if attempt < 2:
                time.sleep(2)
                continue
            raise RuntimeError(f'ASOS HTTP {response.status_code}')
        try:
            payload = response.json()
            header = payload['response']['header']
        except (ValueError, KeyError):
            raise RuntimeError('ASOS JSON 응답 형식 오류. 응답 URL·내용은 출력하지 않습니다.') from None
        code = str(header['resultCode'])
        if code not in ['00', '03']:
            raise RuntimeError(f'ASOS 오류 코드 {code}; 수집을 중단합니다.')
        return payload


def collect_daily(stations, years, key, raw_dir):
    completion = raw_dir / 'collection_complete.json'
    if completion.exists():
        raise FileExistsError('완료된 수집이 이미 있습니다. 새 수집은 별도 raw 폴더를 지정하세요.')
    request_page(key, '108', min(years), 1, rows=1)
    files = []
    for station_id in stations.station_id.astype(str):
        for year in years:
            path = raw_dir / 'observations' / f'{station_id}_{year}.json'
            if path.exists():
                saved = json.loads(path.read_text())
                if saved.get('station_id') != station_id or saved.get('year') != year:
                    raise ValueError('수집 캐시 조건 불일치')
            else:
                items, pages, total = [], [], None
                page = 1
                while total is None or len(items) < total:
                    payload = request_page(key, station_id, year, page)
                    body = payload['response'].get('body', {})
                    total = int(body.get('totalCount', 0))
                    batch = body.get('items', {}).get('item', []) if body.get('items') else []
                    if isinstance(batch, dict):
                        batch = [batch]
                    if total and not batch:
                        raise ValueError('빈 페이지 수집 실패')
                    if any(str(row.get('stnId')) != station_id or not str(row.get('tm', '')).startswith(str(year)) for row in batch):
                        raise ValueError('응답 관측소·연도 불일치')
                    items.extend(batch)
                    if len({row['tm'] for row in items}) != len(items) or len(items) > total:
                        raise ValueError('응답 날짜 중복 또는 페이지 총수 오류')
                    pages.append(payload)
                    page += 1
                saved = dict(station_id=station_id, year=year, collected_at=datetime.now(timezone.utc).isoformat(), pages=pages, records=items)
                path.parent.mkdir(parents=True, exist_ok=True)
                temp = path.with_suffix('.tmp')
                temp.write_text(json.dumps(saved, ensure_ascii=False), encoding='utf-8')
                temp.replace(path)
            files.append(dict(path=str(path.relative_to(raw_dir)), sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
        print(f'[COLLECT] {station_id}: {len(files)}/{len(stations) * len(years)}')
    completion.write_text(json.dumps(dict(source=API_URL, years=list(years), collected_at=datetime.now(timezone.utc).isoformat(), files=files), ensure_ascii=False, indent=2), encoding='utf-8')
