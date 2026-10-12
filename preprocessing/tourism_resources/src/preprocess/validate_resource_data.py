import json
from pathlib import Path

import pandas as pd

from preprocess.classify_resources import TYPES
from preprocess.save_data import preserve_file


def validate_resource_data(df: pd.DataFrame, path: Path, collected_at: str) -> None:
    missing = df["region_code"].isna() | df["region_code"].eq("")
    counted_missing = missing & df["analysis_type"].isin(TYPES)
    report = {
        "unique_contentids": len(df),
        "unclassified_rows": int(df["analysis_type"].eq("unclassified").sum()),
        "excluded_rows": int(df["analysis_type"].eq("excluded").sum()),
        "unmatched_rows": int(missing.sum()),
        "unmatched_counted_rows": int(counted_missing.sum()),
        "collected_at": collected_at,
        "status": "blocked" if counted_missing.any() else "validated",
    }
    preserve_file(path)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    if df["contentid"].duplicated().any():
        raise ValueError("콘텐츠 ID 중복이 남아 있습니다.")
    print("[VALID] 중복 데이터 없음")
    print(f"[VALID] 미분류: {report['unclassified_rows']}개")
    print(f"[VALID] 지역 연결 누락: {report['unmatched_counted_rows']}개")
    if counted_missing.any():
        raise ValueError("집계 대상에 지역 연결 누락이 있습니다. unmatched_regions.csv를 확인하세요.")
