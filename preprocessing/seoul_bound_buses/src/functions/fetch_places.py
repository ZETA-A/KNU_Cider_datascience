import json
import os
from datetime import datetime
from zoneinfo import ZoneInfo

import requests


def fetch_places(query, path, key):
    if path.exists():
        saved = json.loads(path.read_text())
        if saved['query'] != query:
            raise ValueError('장소 검색 캐시 조건 불일치')
        return saved
    if os.getenv('PREPROCESSING_OFFLINE') == '1':
        raise FileNotFoundError('터미널 주소 캐시 없음. 수집·주소 보완을 별도로 실행하세요.')
    try:
        response = requests.get('https://dapi.kakao.com/v2/local/search/keyword.json', headers={'Authorization': f'KakaoAK {key}'}, params={'query': query, 'size': 15}, timeout=30)
        if response.status_code != 200:
            raise RuntimeError(f'장소 조회 HTTP {response.status_code}')
        payload = response.json()
    except requests.RequestException:
        raise RuntimeError('장소 조회 통신 오류') from None
    if not isinstance(payload.get('documents'), list):
        raise ValueError('장소 응답 누락')
    saved = dict(query=query, collected_at=datetime.now(ZoneInfo('Asia/Seoul')).isoformat(), response=payload)
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(saved, ensure_ascii=False).replace(key, '[REDACTED]'))
    temporary.replace(path)
    return saved
