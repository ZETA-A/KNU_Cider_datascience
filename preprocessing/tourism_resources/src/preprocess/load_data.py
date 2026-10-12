import hashlib
import json
from pathlib import Path

import pandas as pd


def load_data(path: Path) -> pd.DataFrame:
    marker = path.parent / "collection_complete.json"
    if not marker.exists():
        raise ValueError("전체 수집 완료 표시가 없습니다.")

    manifest = json.loads(marker.read_text())
    if hashlib.sha256(path.read_bytes()).hexdigest() != manifest["sha256"]:
        raise ValueError("원본 파일이 수집 완료 이후 변경되었습니다.")

    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    if len(df) != manifest["count"]:
        raise ValueError("원본 건수와 수집 건수가 일치하지 않습니다.")

    df.attrs["collected_at"] = manifest["collected_at"]
    print(f"[LOAD] 원본 데이터: {df.shape}")
    return df
