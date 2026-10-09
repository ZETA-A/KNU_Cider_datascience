from pathlib import Path

import pandas as pd


def build_region_reference(path: Path, reference_date: str) -> pd.DataFrame:
    dates = pd.read_csv(path, dtype=str, keep_default_na=False)
    required = {"legal_code", "name", "status", "created_at", "abolished_at"}
    if not required.issubset(dates.columns) or dates["legal_code"].duplicated().any():
        raise ValueError("공식 코드 날짜 자료가 누락되거나 중복됩니다.")
    if not dates["legal_code"].str.fullmatch(r"[0-9]{5}00000").all():
        raise ValueError("공식 시군구 코드 형식이 변경되었습니다.")
    for column in ["created_at", "abolished_at"]:
        nonempty = dates[column].ne("")
        if not dates.loc[nonempty, column].str.fullmatch(r"[0-9]{8}").all():
            raise ValueError("공식 코드 날짜 형식이 변경되었습니다.")
    unknown_end = dates["status"].eq("폐지") & dates["abolished_at"].eq("")
    active = (
        (dates["created_at"].eq("") | dates["created_at"].le(reference_date))
        & (dates["abolished_at"].eq("") | dates["abolished_at"].gt(reference_date))
        & ~unknown_end
    )
    records = []
    for row in dates.loc[active].itertuples():
        parts = row.name.split()
        if row.name == "세종특별자치시":
            parts = [row.name, row.name]
        records.append({
            "province": parts[0], "region": " ".join(parts[1:]),
            "region_code": row.legal_code[:5], "reference_date": reference_date,
        })
    reference = pd.DataFrame(records)
    reference = reference.loc[~reference["region"].str.contains(r"시\s+.+구$")].copy()
    if reference["region_code"].duplicated().any() or reference.duplicated(["province", "region"]).any():
        raise ValueError("기준 시군구 코드표에 중복이 있습니다.")
    print(f"[CHECK] {reference_date} 기준 시군구: {len(reference)}개 (일반구 상위 시 합산)")
    return reference.sort_values("region_code").reset_index(drop=True)
