import io
import json
import zipfile
from datetime import datetime
from pathlib import Path

import requests


def download_region_codes(url: str, raw_data_dir: Path) -> None:
    response = requests.post(url, data={"codeseId": "법정동코드"}, timeout=60)
    response.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        data = archive.read("법정동코드 전체자료.txt")
    if not data.decode("cp949").startswith("법정동코드\t법정동명\t폐지여부"):
        raise ValueError("공식 코드표 형식이 변경되었습니다.")
    raw_data_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%dT%H%M%S%f")
    snapshot = raw_data_dir / "code_snapshots" / timestamp
    snapshot.mkdir(parents=True, exist_ok=True)
    (snapshot / "legal_region_codes.zip").write_bytes(response.content)
    (snapshot / "legal_region_codes.txt").write_bytes(data)
    metadata = json.dumps({
        "source": "https://www.code.go.kr/stdcode/regCodeL.do",
        "download_url": url,
        "collected_at": datetime.now().astimezone().isoformat(),
        "snapshot": str(snapshot.relative_to(raw_data_dir)),
        "code_definition": "법정동코드 앞 5자리인 시군구 코드",
    }, ensure_ascii=False, indent=2)
    (snapshot / "region_code_source.json").write_text(metadata, encoding="utf-8")
    for name in ["legal_region_codes.txt", "region_code_source.json"]:
        path = raw_data_dir / name
        if path.exists():
            previous = raw_data_dir / "archive" / timestamp
            previous.mkdir(parents=True, exist_ok=True)
            path.replace(previous / name)
    (raw_data_dir / "legal_region_codes.txt").write_bytes(data)
    (raw_data_dir / "region_code_source.json").write_text(metadata, encoding="utf-8")
    print("[SAVE] 공식 법정동 코드 전체자료")
