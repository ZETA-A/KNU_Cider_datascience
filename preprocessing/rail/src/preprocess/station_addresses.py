from pathlib import Path

import pandas as pd

from .map_regions import map_regions

KEYS = ["지역", "역이름"]


def add_station_addresses(stations, address_path):
    addresses = pd.read_csv(address_path, dtype=str).fillna("")
    if addresses.duplicated(KEYS).any() or addresses[KEYS].eq("").any().any():
        raise ValueError("주소표의 역 식별값이 비어 있거나 중복됩니다.")
    if addresses[["주소", "시군구", "주소출처"]].eq("").any().any():
        raise ValueError("역 주소표에 미확인 주소·시군구·출처가 있습니다.")

    added_columns = [column for column in addresses if column not in KEYS]
    original = stations.drop(columns=added_columns, errors="ignore")
    result = original.merge(addresses, on=KEYS, how="left", validate="many_to_one")
    missing = result.loc[result["시군구"].isna(), KEYS]
    if not missing.empty:
        raise ValueError(f"주소를 확인해야 하는 역이 있습니다. {missing.to_dict('records')}")
    return result


def save_with_addresses(raw_path, address_path):
    raw_path = Path(raw_path)
    stations = pd.read_csv(raw_path, dtype=str).fillna("")
    enriched = map_regions(add_station_addresses(stations, address_path))
    backup_path = raw_path.with_name(raw_path.stem + "_before_addresses.csv")
    if not backup_path.exists():
        backup_path.write_bytes(raw_path.read_bytes())
    temporary = raw_path.with_suffix(".csv.tmp")
    enriched.to_csv(temporary, index=False, encoding="utf-8-sig")
    temporary.replace(raw_path)
    return enriched
