import csv
import html
import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import pandas as pd
import requests


def request_region_dates(code: str) -> dict:
    params = {
        "regionCd": code, "disuseAt": "ALL",
        "chkCrtDt": "0", "chkClsDt": "0", "chkWantCnt": "2",
    }
    for attempt in range(3):
        response = requests.get(
            "https://www.code.go.kr/stdcode/regCodeL.do", params=params, timeout=30
        )
        response.raise_for_status()
        match = re.search(
            r'<td class="table_left">' + code + r'</td>(.*?)</tr>', response.text, re.S
        )
        if match:
            cells = re.findall(r"<td[^>]*>(.*?)</td>", match.group(1), re.S)
            cells = [
                html.unescape(re.sub(r"<[^>]*>", "", cell)).replace("&nbsp", "").strip()
                for cell in cells
            ]
            if len(cells) != 4:
                raise ValueError("공식 코드 날짜 조회 화면이 변경되었습니다.")
            return dict(
                legal_code=code, name=cells[0], status=cells[1],
                created_at=cells[2], abolished_at=cells[3],
            )
    raise ValueError(f"코드 날짜 조회 실패: {code}")


def collect_region_dates(raw_data_dir: Path) -> None:
    with (raw_data_dir / "legal_region_codes.txt").open(encoding="cp949") as file:
        source = list(csv.DictReader(file, delimiter="\t"))
    codes = []
    for row in source:
        code, parts = row["법정동코드"], row["법정동명"].split()
        eligible = len(parts) == 2 or row["법정동명"] == "세종특별자치시" or (
            len(parts) == 3 and parts[1].endswith("시") and parts[2].endswith("구")
        )
        if code.endswith("00000") and eligible:
            codes.append(code)
    timestamp = datetime.now().strftime("%Y%m%dT%H%M%S%f_dates")
    snapshot = raw_data_dir / "code_snapshots" / timestamp
    snapshot.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=4) as executor:
        rows = list(executor.map(request_region_dates, sorted(set(codes))))
    df = pd.DataFrame(rows)
    snapshot_file = snapshot / "region_code_dates.csv"
    df.to_csv(snapshot_file, index=False, encoding="utf-8-sig")
    (snapshot / "collection_complete.json").write_text(json.dumps({
        "source": "https://www.code.go.kr/stdcode/regCodeL.do",
        "collected_at": datetime.now().astimezone().isoformat(),
        "records": len(df),
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    target = raw_data_dir / snapshot_file.name
    if target.exists():
        archive = raw_data_dir / "archive" / timestamp
        archive.mkdir(parents=True, exist_ok=True)
        target.replace(archive / target.name)
    target.write_bytes(snapshot_file.read_bytes())
    print(f"[SAVE] region_code_dates.csv {df.shape}")
