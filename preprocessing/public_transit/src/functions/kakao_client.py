import hashlib
import json
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

URLS = {'places': 'https://dapi.kakao.com/v2/local/search/keyword.json', 'routes': 'https://dapi.kakao.com/v2/routing/publictraffic'}


def read_key(path: Path):
    if not path.exists():
        raise FileNotFoundError(f'{path}에 KAKAO_REST_API_KEY를 설정하세요.')
    for line in path.read_text().splitlines():
        if '=' in line and not line.lstrip().startswith('#'):
            name, value = line.split('=', 1)
            if name.strip() == 'KAKAO_REST_API_KEY' and value.strip():
                return value.strip().strip(chr(34)).strip(chr(39))
    raise ValueError('카카오 REST API 키 누락')


class KakaoClient:
    def __init__(self, key, raw_dir, max_calls=500):
        if not 1 <= max_calls <= 500:
            raise ValueError('수집 한도는 API별 하루 500건 이하로 설정하세요.')
        self.key, self.raw_dir, self.max_calls = key, raw_dir, max_calls
        raw_dir.mkdir(parents=True, exist_ok=True)
        self.session = requests.Session()
        self.session.headers.update({'Authorization': f'KakaoAK {key}'})

    def fetch(self, kind, label, params):
        path = self.raw_dir / kind / f'{label}.json'
        request = {'url': URLS[kind], 'params': params}
        fingerprint = hashlib.sha256(json.dumps(request, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        if path.exists():
            saved = json.loads(path.read_text())
            if saved['request_hash'] != fingerprint:
                archive = self.raw_dir / 'archive' / datetime.now(ZoneInfo('Asia/Seoul')).strftime('%Y%m%d_%H%M%S_%f') / kind
                archive.mkdir(parents=True, exist_ok=True)
                path.replace(archive / path.name)
            else:
                return saved
        for attempt in range(3):
            ledger_path = self.raw_dir / 'request_counts.json'
            ledger = json.loads(ledger_path.read_text()) if ledger_path.exists() else {}
            today = datetime.now(ZoneInfo('Asia/Seoul')).date().isoformat()
            counter = ledger.setdefault(today, {})
            if counter.get(kind, 0) >= self.max_calls:
                raise RuntimeError('하루 수집 한도 도달. 저장된 응답은 다음 실행에 재사용합니다.')
            counter[kind] = counter.get(kind, 0) + 1
            ledger_path.write_text(json.dumps(ledger, indent=2))
            try:
                response = self.session.get(URLS[kind], params=params, timeout=45)
            except requests.RequestException:
                if attempt < 2:
                    time.sleep(2)
                    continue
                raise RuntimeError('카카오 네트워크 오류. 키 보호를 위해 요청 상세는 출력하지 않습니다.') from None
            if response.status_code in [401, 403, 429]:
                raise RuntimeError(f'카카오 HTTP {response.status_code}: 인증·권한·무료 쿼터를 확인하세요. 수집 중단.')
            if response.status_code != 200:
                if response.status_code >= 500 and attempt < 2:
                    time.sleep(2)
                    continue
                raise RuntimeError(f'카카오 HTTP {response.status_code}: 정상 경로 없음으로 처리하지 않습니다.')
            try:
                payload = response.json()
            except ValueError:
                raise RuntimeError('카카오 JSON 응답 오류') from None
            saved = dict(request=request, request_hash=fingerprint, collected_at=datetime.now(ZoneInfo('Asia/Seoul')).isoformat(), response=payload)
            text = json.dumps(saved, ensure_ascii=False).replace(self.key, '[REDACTED]')
            path.parent.mkdir(parents=True, exist_ok=True)
            temporary = path.with_suffix('.tmp')
            temporary.write_text(text, encoding='utf-8')
            temporary.replace(path)
            time.sleep(0.15)
            return saved
