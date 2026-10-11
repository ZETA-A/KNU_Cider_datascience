import csv
import html
import io
import json
import re
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import pandas as pd
import requests


def request_dates(code):
    params = {"regionCd": code, "disuseAt": "ALL", "chkCrtDt": "0", "chkClsDt": "0", "chkWantCnt": "2"}
    response = requests.get("https://www.code.go.kr/stdcode/regCodeL.do", params=params, timeout=30)
    response.raise_for_status()
    match = re.search(r'<td class="table_left">' + code + r'</td>(.*?)</tr>', response.text, re.S)
    if not match:
        raise ValueError(f"공식 코드 날짜 조회 실패: {code}")
    cells = re.findall(r"<td[^>]*>(.*?)</td>", match.group(1), re.S)
    cells = [html.unescape(re.sub(r"<[^>]*>", "", c)).replace("&nbsp", "").strip() for c in cells]
    if len(cells) != 4:
        raise ValueError("공식 코드 날짜 화면 형식 변경")
    return dict(legal_code=code, name=cells[0], status=cells[1], created_at=cells[2], abolished_at=cells[3])


def collect_region_codes(raw_dir: Path):
    response = requests.post("https://www.code.go.kr/etc/codeFullDown.do", data={"codeseId":"법정동코드"}, timeout=60)
    response.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        data = archive.read("법정동코드 전체자료.txt")
    rows = list(csv.DictReader(io.StringIO(data.decode("cp949")), delimiter="\t"))
    codes = sorted({r["법정동코드"] for r in rows if r["법정동코드"].endswith("00000") and (
        len(r["법정동명"].split()) == 2 or r["법정동명"] == "세종특별자치시"
        or (len(r["법정동명"].split()) == 3 and r["법정동명"].split()[1].endswith("시") and r["법정동명"].split()[2].endswith("구"))
    )})
    with ThreadPoolExecutor(max_workers=4) as executor:
        dates = []
        for item in executor.map(request_dates, codes):
            dates.append(item)
            if len(dates) % 100 == 0:
                print(f"[COLLECT] 공식 코드 날짜: {len(dates)}/{len(codes)}", flush=True)
    raw_dir.mkdir(parents=True, exist_ok=True)
    names = ["legal_region_codes.txt", "region_code_dates.csv", "region_code_source.json"]
    archive = raw_dir / "archive" / datetime.now().strftime("%Y%m%dT%H%M%S%f")
    for name in names:
        path = raw_dir / name
        if path.exists():
            archive.mkdir(parents=True, exist_ok=True)
            path.replace(archive / name)
    (raw_dir / names[0]).write_bytes(data)
    pd.DataFrame(dates).to_csv(raw_dir / names[1], index=False, encoding="utf-8-sig")
    (raw_dir / names[2]).write_text(json.dumps({
        "source":"https://www.code.go.kr/stdcode/regCodeL.do",
        "collected_at":datetime.now().astimezone().isoformat(), "date_records":len(dates),
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print("[SAVE] 공식 코드표·날짜·출처 (HTML 저장 없음)")
