import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import pandas as pd

from collect.download_codes import download_codes
from collect.request_dates import request_dates
from save_data import preserve_existing


def collect_all(raw_dir: Path, download_url: str, lookup_url: str, max_workers: int):
    data, codes = download_codes(download_url)
    rows = []
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        for row in executor.map(lambda code: request_dates(code, lookup_url), codes):
            rows.append(row)
            if len(rows) % 100 == 0:
                print(f"[COLLECT] 코드 날짜: {len(rows)}/{len(codes)}", flush=True)
    dates = pd.DataFrame(rows)
    if len(dates) != len(codes) or dates.legal_code.duplicated().any():
        raise ValueError("공식 날짜 자료가 누락되거나 중복되었습니다.")
    raw_dir.mkdir(parents=True, exist_ok=True)
    names = ["legal_region_codes.txt", "region_code_dates.csv", "collection_complete.json"]
    preserve_existing([raw_dir / name for name in names], raw_dir)
    (raw_dir / names[0]).write_bytes(data)
    dates.to_csv(raw_dir / names[1], index=False, encoding="utf-8-sig")
    (raw_dir / names[2]).write_text(json.dumps({
        "source": lookup_url, "download_url": download_url,
        "collected_at": datetime.now().astimezone().isoformat(),
        "date_records": len(dates),
        "legal_codes_sha256": hashlib.sha256(data).hexdigest(),
        "dates_sha256": hashlib.sha256((raw_dir / names[1]).read_bytes()).hexdigest(),
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[SAVE] 공식 시군구 날짜 자료 {dates.shape}")
    print("수집 완료")
