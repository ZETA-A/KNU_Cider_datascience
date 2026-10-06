import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from collect.collect_pages import collect_pages
from collect.request_page import request_page
from preprocess.classify_resources import create_classification
from preprocess.save_data import save_data


def collect_all(
    raw_data_dir: Path,
    service_key: str,
    url: str,
    num_of_rows: int,
) -> Path:
    now = datetime.now(ZoneInfo("Asia/Seoul"))
    snapshots = sorted(
        path for path in raw_data_dir.glob(f"{now:%Y%m%d}T*")
        if path.is_dir() and (path / "collection_complete.json").exists()
    )

    if snapshots:
        print(f"{snapshots[-1].name} 이미 존재 → 건너뜀")
        return snapshots[-1]

    snapshot = raw_data_dir / now.strftime("%Y%m%dT%H%M%S%f")
    snapshot.mkdir(parents=True, exist_ok=False)

    try:
        codes = collect_pages(
            "lclsSystmCode2", snapshot / "classification_pages",
            service_key, url, num_of_rows, lclsSystmListYn="Y",
        )
        regions = collect_pages(
            "ldongCode2", snapshot / "region_pages",
            service_key, url, num_of_rows, lDongListYn="Y",
        )

        if codes.empty or regions.empty:
            raise ValueError("분류코드 또는 지역코드가 비어 있습니다.")

        save_data(codes, snapshot / "classification_codes.csv")
        save_data(regions, snapshot / "region_codes.csv")

        sample = request_page("areaBasedList2", 1, service_key, url, 10, arrange="A")
        (snapshot / "sample.json").write_text(
            json.dumps(sample, ensure_ascii=False, indent=2), encoding="utf-8",
        )
        sample_items = sample["response"]["body"]["items"]["item"]
        if isinstance(sample_items, dict):
            sample_items = [sample_items]
        required = {
            "contentid", "contenttypeid", "lDongRegnCd", "lDongSignguCd",
            "lclsSystm1", "lclsSystm2", "lclsSystm3",
        }
        if not sample_items or any(not required.issubset(item) for item in sample_items):
            raise ValueError("샘플 응답의 필수 필드가 명세와 다릅니다.")

        classification = create_classification(codes)
        save_data(classification, snapshot / "analysis_classification.csv")

        df = collect_pages(
            "areaBasedList2", snapshot / "resource_pages",
            service_key, url, num_of_rows, arrange="A",
        )
        save_data(df, snapshot / "resources.csv")

        manifest = {
            "count": len(df),
            "collected_at": datetime.now(ZoneInfo("Asia/Seoul")).isoformat(),
            "approval": "API success",
            "source": "https://www.data.go.kr/data/15101578/openapi.do",
            "definition": "수집일 기준 TourAPI 등록 관광자원 수",
        }
        (snapshot / "collection_complete.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8",
        )

    except Exception:
        print()
        print(f"{snapshot.name} 수집 실패")
        raise

    return snapshot
