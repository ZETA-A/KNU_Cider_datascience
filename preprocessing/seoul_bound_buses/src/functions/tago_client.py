import json
import threading
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

BASES = {'express': 'ExpBusInfo', 'intercity': 'SuburbsBusInfo'}
OPERATIONS = {
    'express': {'cities': 'GetCtyCodeList', 'terminals': 'GetExpBusTrminlList', 'schedules': 'GetStrtpntAlocFndExpbusInfo'},
    'intercity': {'cities': 'GetCtyCodeList', 'terminals': 'GetSuberbsBusTrminlList', 'schedules': 'GetStrtpntAlocFndSuberbsBusInfo'},
}


def now():
    return datetime.now(ZoneInfo('Asia/Seoul'))


def read_keys(path):
    values = {}
    for line in path.read_text().splitlines():
        if '=' in line and not line.lstrip().startswith('#'):
            name, value = line.split('=', 1)
            values[name.strip()] = value.strip().strip('"').strip("'")
    keys = {kind: values.get(name) or values.get('TAGO_SERVICE_KEY') for kind, name in [('express', 'TAGO_EXPRESS_BUS_SERVICE_KEY'), ('intercity', 'TAGO_INTERCITY_BUS_SERVICE_KEY')]}
    if not all(keys.values()):
        raise ValueError('.env에 TAGO_SERVICE_KEY 또는 서비스별 인증키를 설정하세요.')
    return keys


def items(body):
    container = body.get('items')
    if not container:
        return []
    rows = container.get('item', [])
    return [rows] if isinstance(rows, dict) else rows


class TagoClient:
    def __init__(self, keys, raw_dir, limit=9500):
        self.keys, self.raw_dir, self.limit = keys, Path(raw_dir), limit
        self.lock = threading.Lock()
        self.sessions = threading.local()
        self.raw_dir.mkdir(parents=True, exist_ok=True)

    def fetch(self, service, operation, label, params=None):
        params = {'_type': 'json', **(params or {})}
        url = f'https://apis.data.go.kr/1613000/{BASES[service]}/{OPERATIONS[service][operation]}'
        path = self.raw_dir / service / operation / f'{label}.json'
        request = dict(url=url, params=params)
        if path.exists():
            saved = json.loads(path.read_text())
            if saved['request'] != request:
                raise ValueError('캐시 조회 조건 불일치. 원본 보존 후 다른 raw 폴더를 지정하세요.')
            return saved
        for attempt in range(3):
            if 'depPlandTime' in params and params['depPlandTime'] != now().strftime('%Y%m%d'):
                raise RuntimeError('기준일이 바뀌어 수집을 중단합니다. 서로 다른 날짜를 합산하지 않습니다.')
            with self.lock:
                ledger_file = self.raw_dir.parent / 'request_counts.json'
                ledger = json.loads(ledger_file.read_text()) if ledger_file.exists() else {}
                counts = ledger.setdefault(now().date().isoformat(), {})
                if counts.get(service, 0) >= self.limit:
                    raise RuntimeError(f'{service}: 일일 자체 한도 도달. 캐시를 보존하고 중단합니다.')
                counts[service] = counts.get(service, 0) + 1
                ledger_file.write_text(json.dumps(ledger, indent=2))
            try:
                if not hasattr(self.sessions, 'client'):
                    self.sessions.client = requests.Session()
                response = self.sessions.client.get(url, params={'serviceKey': self.keys[service], **params}, timeout=40)
                payload = response.json() if response.status_code == 200 else None
            except (requests.RequestException, ValueError):
                if attempt < 2:
                    time.sleep(2)
                    continue
                raise RuntimeError(f'{service}: 통신·JSON 오류. 인증정보 보호를 위해 상세 요청은 출력하지 않습니다.') from None
            if response.status_code != 200:
                raise RuntimeError(f'{service}: HTTP {response.status_code}. 정상 배차 0건으로 처리하지 않습니다.')
            header = payload.get('response', {}).get('header', {})
            if str(header.get('resultCode')) != '00':
                raise RuntimeError(f'{service}: API 결과 코드 {header.get("resultCode")}. 인증·쿼터·서비스 상태를 확인하세요.')
            if not isinstance(payload['response'].get('body'), dict):
                raise ValueError('정상 응답의 body 누락')
            saved = dict(request=request, collected_at=now().isoformat(), response=payload)
            text = json.dumps(saved, ensure_ascii=False)
            for key in self.keys.values():
                text = text.replace(key, '[REDACTED]')
            path.parent.mkdir(parents=True, exist_ok=True)
            temporary = path.with_suffix('.tmp')
            temporary.write_text(text, encoding='utf-8')
            temporary.replace(path)
            time.sleep(0.05)
            return saved

    def pages(self, service, operation, label, params=None):
        rows, total, page = [], None, 1
        while True:
            saved = self.fetch(service, operation, f'{label}_{page:03}', {**(params or {}), 'numOfRows': 1000, 'pageNo': page})
            body = saved['response']['response']['body']
            if int(body['pageNo']) != page:
                raise ValueError('응답 페이지 번호 불일치')
            count = int(body['totalCount'])
            if total is not None and count != total:
                raise ValueError('페이지 사이 전체 건수 변동. 같은 기준으로 재수집이 필요합니다.')
            total = count
            batch = items(body)
            rows.extend(batch)
            if len(rows) == total:
                return rows
            if not batch or len(rows) > total:
                raise ValueError('페이지 건수와 totalCount 불일치')
            page += 1
