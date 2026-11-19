from pathlib import Path
import sys

import pandas as pd

CODE_DIR = Path(__file__).resolve().parents[3] / "region_code"
sys.path.insert(0, str(CODE_DIR / "src"))

from region_lookup import find_region, load_region_lookup

REFERENCE_FILE = CODE_DIR / "data" / "processed" / "region_codes.csv"
CROSSWALK_FILE = CODE_DIR / "data" / "processed" / "region_crosswalk.csv"
REFERENCE_DATE = "20251231"
REGION_ADJUSTMENTS = {
    ("인천광역시", "영종구"): "중구",
    ("인천광역시", "서해구"): "서구",
}
MAPPING_COLUMNS = ["region_code", "province", "region", "region_reference_date", "region_mapping_method"]


def map_regions(stations):
    reference = pd.read_csv(REFERENCE_FILE, dtype=str, keep_default_na=False)
    if reference["region_code"].duplicated().any():
        raise ValueError("공통 지역코드표에 중복이 있습니다.")
    if not reference["reference_date"].eq(REFERENCE_DATE).all():
        raise ValueError(f"공통 코드표의 기준일은 {REFERENCE_DATE}이어야 합니다.")
    lookup = load_region_lookup(CROSSWALK_FILE)
    mappings = []
    unresolved = []
    for row in stations.to_dict("records"):
        province, region = row["지역"], row["시군구"]
        adjusted = REGION_ADJUSTMENTS.get((province, region), region)
        match = find_region(province, adjusted, lookup)
        method = "공통 연결표"
        if adjusted != region:
            method = "2026년 분구 전 지역으로 연결"
        parts = region.split()
        if match is None and len(parts) == 2 and parts[0].endswith("시") and parts[1].endswith("구"):
            match = find_region(province, region.split()[0], lookup)
            method = "신설 일반구를 상위 시로 연결"
        if match is None:
            unresolved.append({key: row[key] for key in ["지역", "역이름", "시군구"]})
            continue
        mappings.append({**match, "region_reference_date": REFERENCE_DATE,
                         "region_mapping_method": method})
    if unresolved:
        raise ValueError(f"지역코드 미연결 {len(unresolved)}건: {unresolved}")
    mapped = pd.DataFrame(mappings, index=stations.index)
    if not mapped["region_code"].isin(reference["region_code"]).all():
        raise ValueError("연결 결과에 기준표 밖의 지역코드가 있습니다.")
    return pd.concat([stations.drop(columns=MAPPING_COLUMNS, errors="ignore"), mapped], axis=1)
