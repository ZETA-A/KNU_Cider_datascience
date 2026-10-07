import hashlib
import json
from pathlib import Path

import pandas as pd

from preprocess.build_reference import build_reference
from save_data import save_data, preserve_existing

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DATA_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
REFERENCE_DATE = "20251231"
REGION_FILE = PROCESSED_DIR / "region_codes.csv"
CROSSWALK_FILE = PROCESSED_DIR / "region_crosswalk.csv"


def main():
    dates_file = RAW_DATA_DIR / "region_code_dates.csv"
    metadata = json.loads((RAW_DATA_DIR / "collection_complete.json").read_text(encoding="utf-8"))
    for path, field in [
        (dates_file, "dates_sha256"), (RAW_DATA_DIR / "legal_region_codes.txt", "legal_codes_sha256"),
    ]:
        if hashlib.sha256(path.read_bytes()).hexdigest() != metadata[field]:
            raise ValueError("원본이 수집 완료 기록과 다릅니다.")
    dates = pd.read_csv(dates_file, dtype=str, keep_default_na=False)
    if len(dates) != metadata["date_records"]:
        raise ValueError("날짜 수집 건수 불일치")
    reference, crosswalk = build_reference(dates, REFERENCE_DATE)
    save_data(reference, REGION_FILE, RAW_DATA_DIR)
    save_data(crosswalk, CROSSWALK_FILE, RAW_DATA_DIR)
    marker = RAW_DATA_DIR / "preprocessing_complete.json"
    preserve_existing([marker], RAW_DATA_DIR)
    marker.write_text(json.dumps({
        **metadata, "reference_date":REFERENCE_DATE,
        "regions":len(reference), "crosswalk_rows":len(crosswalk),
        "unknown_creation_dates":"생성일 빈값에는 하한 제한을 적용하지 않음",
        "unknown_abolition_dates":"폐지 상태인데 폐지일이 없는 코드는 제외",
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print("전처리 완료")


if __name__ == "__main__":
    main()
