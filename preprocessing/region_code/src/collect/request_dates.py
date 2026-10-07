import html
import re
import time

import requests


def request_dates(code: str, url: str):
    params = {
        "regionCd": code, "disuseAt": "ALL",
        "chkCrtDt": "0", "chkClsDt": "0", "chkWantCnt": "2",
    }
    for attempt in range(3):
        try:
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            match = re.search(r'<td class="table_left">' + code + r'</td>(.*?)</tr>', response.text, re.S)
            if not match:
                raise ValueError("조회 결과 누락")
            cells = re.findall(r"<td[^>]*>(.*?)</td>", match.group(1), re.S)
            cells = [html.unescape(re.sub(r"<[^>]*>", "", cell)).replace("&nbsp", "").strip() for cell in cells]
            if len(cells) != 4:
                raise ValueError("조회 화면 형식 변경")
            return dict(legal_code=code, name=cells[0], status=cells[1], created_at=cells[2], abolished_at=cells[3])
        except (requests.RequestException, ValueError):
            if attempt < 2:
                time.sleep(2)
    raise RuntimeError(f"공식 코드 날짜 조회 실패: {code}")
