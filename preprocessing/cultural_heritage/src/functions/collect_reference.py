import json
import re

import pandas as pd
from bs4 import BeautifulSoup
import requests

from functions.heritage_client import now

GUIDE_URL = 'https://www.khs.go.kr/html/HtmlPage.do?pg=/publicinfo/pbinfo3_0202.jsp&mn=NS_04_04_03'


def collect_reference(client):
    path = client.raw_dir / 'api_guide.json'
    if path.exists():
        saved = json.loads(path.read_text())
        soup = BeautifulSoup(saved['html'], 'html.parser')
    else:
        response = requests.get(GUIDE_URL, timeout=40)
        response.raise_for_status()
        saved = dict(url=GUIDE_URL, collected_at=now(), html=response.text)
        soup = BeautifulSoup(response.text, 'html.parser')
        path.write_text(json.dumps(saved, ensure_ascii=False))
    tables = {}
    for row in soup.find_all('tr'):
        heading, cell = row.find('th'), row.find('td')
        if heading and cell and heading.get_text(strip=True) in ['종목코드', '시도코드']:
            text = cell.get_text(' ', strip=True)
            matches = re.findall(r'(\d{2}|ZZ)\s*:\s*(.*?)(?=\s+(?:\d{2}|ZZ)\s*:|$)', text)
            tables[heading.get_text(strip=True)] = pd.DataFrame(matches, columns=['code', 'name'])
    if set(tables) != {'종목코드', '시도코드'}:
        raise ValueError('공식 분류·시도 코드표 확인 실패')
    for name, frame in tables.items():
        if frame.code.duplicated().any() or frame.empty:
            raise ValueError('공식 코드표 중복·누락')
    regions = []
    for province in tables['시도코드'].itertuples(index=False):
        _, root = client.cached('regions', province.code, {'ccbaCtcd': province.code})
        if root.findtext('msg') != '성공':
            if root.findtext('msg') == '시도코드를 확인해주세요.':
                regions.append(dict(api_province_code=province.code, api_province=province.name, api_region_code='', api_region='', code_status='retired' if province.name.startswith('(구)') else 'unavailable'))
                continue
            raise ValueError(f'{province.code}: 시군구 코드 조회 실패')
        for item in root.findall('item'):
            regions.append(dict(api_province_code=province.code, api_province=province.name, api_region_code=item.findtext('ccbaLcto'), api_region=item.findtext('ccbaLctoNm'), code_status='available'))
    return tables['종목코드'], tables['시도코드'], pd.DataFrame(regions)
