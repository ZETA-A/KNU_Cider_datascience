import json
import threading
import time
from datetime import datetime
from zoneinfo import ZoneInfo
from xml.etree import ElementTree as ET

import requests

BASE_URL = 'https://www.khs.go.kr'
ENDPOINTS = {'list': '/cha/SearchKindOpenapiList.do', 'detail': '/cha/SearchKindOpenapiDt.do', 'regions': '/common/heritage/selectSearchGugunCdOpenApi.jsp'}


def now():
    return datetime.now(ZoneInfo('Asia/Seoul')).isoformat()


def parse_xml(text):
    root = ET.fromstring(text)
    if root.tag != 'result':
        raise ValueError('국가유산 XML 응답 형식 변경')
    return root


def fields(element):
    return {child.tag: ''.join(child.itertext()).strip() for child in element}


class HeritageClient:
    def __init__(self, raw_dir):
        self.raw_dir = raw_dir
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self.sessions = threading.local()

    def request(self, kind, params):
        if not hasattr(self.sessions, 'client'):
            self.sessions.client = requests.Session()
        for attempt in range(3):
            try:
                response = self.sessions.client.get(BASE_URL + ENDPOINTS[kind], params=params, timeout=40)
                if response.status_code in [403, 429]:
                    raise RuntimeError(f'국가유산 HTTP {response.status_code}: 수집 중단')
                response.raise_for_status()
                root = parse_xml(response.content)
                text = response.content.decode('utf-8-sig')
                time.sleep(0.05)
                return dict(url=BASE_URL + ENDPOINTS[kind], params=params, collected_at=now(), xml=text), root
            except (requests.RequestException, ET.ParseError):
                if attempt == 2:
                    raise RuntimeError('국가유산 통신·XML 오류. 수집 실패를 0건으로 처리하지 않습니다.') from None
                time.sleep(2)

    def cached(self, kind, label, params):
        path = self.raw_dir / kind / f'{label}.json'
        if path.exists():
            saved = json.loads(path.read_text())
            if saved['params'] != params:
                raise ValueError('저장된 원본과 조회 조건 불일치')
            return saved, parse_xml(saved['xml'])
        saved, root = self.request(kind, params)
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix('.tmp')
        temporary.write_text(json.dumps(saved, ensure_ascii=False))
        temporary.replace(path)
        return saved, root
