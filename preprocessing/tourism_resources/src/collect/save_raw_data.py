import hashlib
import json
from pathlib import Path

import pandas as pd

from preprocess.save_data import save_data, preserve_file


def save_raw_data(snapshot: Path, output_path: Path) -> None:
    manifest = json.loads((snapshot / "collection_complete.json").read_text())
    df = pd.read_csv(snapshot / "resources.csv", dtype=str, keep_default_na=False)
    if len(df) != manifest["count"]:
        raise ValueError("원본 건수와 수집 완료 표시가 일치하지 않습니다.")

    print()
    print("전체 원본 데이터:", df.shape)
    save_data(df, output_path)

    for filename in ["classification_codes.csv", "region_codes.csv", "analysis_classification.csv"]:
        table = pd.read_csv(snapshot / filename, dtype=str, keep_default_na=False)
        save_data(table, output_path.parent / filename)

    manifest["snapshot"] = str(snapshot.resolve())
    manifest["sha256"] = hashlib.sha256(output_path.read_bytes()).hexdigest()
    marker = output_path.parent / "collection_complete.json"
    preserve_file(marker)
    marker.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print("전체 파일 저장:", output_path)
