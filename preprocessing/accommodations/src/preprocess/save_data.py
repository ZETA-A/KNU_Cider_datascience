from datetime import datetime
import hashlib
import json
from pathlib import Path

import pandas as pd

from preprocess.columns import ACCOMMODATION_TYPE_COLUMNS


def save_data(df: pd.DataFrame, path: Path):
    path.parent.mkdir(parents=True,exist_ok=True)
    temporary = path.with_suffix(".tmp")
    df.to_csv(temporary,index=False,encoding="utf-8-sig")
    if path.exists():
        raw = path.parent if path.parent.name == "raw" else path.parent.parent / "raw"
        archive = raw / "archive" / datetime.now().strftime("%Y%m%dT%H%M%S%f")
        archive.mkdir(parents=True,exist_ok=True)
        path.replace(archive / path.name)
    temporary.replace(path)
    print(f"[SAVE] {path.name} {df.shape}")


def save_metadata(raw_dir: Path, source_file: Path, reference_date: str):
    path = raw_dir / "preprocessing_metadata.json"
    if path.exists():
        archive = raw_dir / "archive" / datetime.now().strftime("%Y%m%dT%H%M%S%f")
        archive.mkdir(parents=True,exist_ok=True)
        path.replace(archive / path.name)
    path.write_text(json.dumps({
        "source_file":source_file.name,
        "source_sha256":hashlib.sha256(source_file.read_bytes()).hexdigest(),
        "source_encoding":"cp949", "region_reference_date":reference_date,
        "preprocessed_at":datetime.now().astimezone().isoformat(),
        "definition":"인허가·폐업 기록으로 복원한 연말 존속 인허가 항목 수. 실제 영업 여부 추정.",
        "count_basis":"관리번호별 인허가 항목, 전체 업태 포함",
        "type_basis":"공식 업태구분명별 연말 보수적 추정치",
        "type_columns":ACCOMMODATION_TYPE_COLUMNS,
        "uncertainty":"연말 포함 여부 미확인 항목은 accommodation_count에서 제외하고 uncertain_accommodation_count에 기록",
        "growth":"보수적 추정치의 전년 대비 백분율. 전년도 0이면 결측. 2023년은 2022년 말 추정치 사용",
        "addresses":"현재 등록 주소를 2025년 말 지역 체계에 연결. 과거 소재지 변경 이력은 복원할 수 없음",
    },ensure_ascii=False,indent=2),encoding="utf-8")
