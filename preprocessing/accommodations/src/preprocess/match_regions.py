import re
from collections import defaultdict
from pathlib import Path

import pandas as pd

PROVINCES = {"강원도":"강원특별자치도", "전라북도":"전북특별자치도"}
INCHEON_PREDECESSORS = {
    "제물포구":{"중구","동구"}, "영종구":{"중구"},
    "검단구":{"서구"}, "서해구":{"서구"},
}


def build_reference(path: Path, reference_date: str):
    dates = pd.read_csv(path, dtype=str, keep_default_na=False)
    active = (
        (dates.created_at.eq("") | dates.created_at.le(reference_date))
        & (dates.abolished_at.eq("") | dates.abolished_at.gt(reference_date))
        & ~(dates.status.eq("폐지") & dates.abolished_at.eq(""))
    )
    records = []
    all_codes = []
    for row in dates.loc[active].itertuples():
        parts = row.name.split()
        province = parts[0]
        region = parts[1] if len(parts) > 1 else province
        all_codes.append((row.legal_code[:5], province, region))
        if len(parts) <= 2:
            records.append(dict(province=province, region=region, region_code=row.legal_code[:5]))
    reference = pd.DataFrame(records).sort_values("region_code").reset_index(drop=True)
    if reference.region_code.duplicated().any() or reference.duplicated(["province","region"]).any():
        raise ValueError("기준 지역 코드 중복")
    lookup = {(r.province,r.region):r.region_code for r in reference.itertuples()}
    parents = {code:lookup[(province,region)] for code,province,region in all_codes}
    print(f"[CHECK] {reference_date} 기준 지역: {len(reference)}개")
    return reference, parents


def match_regions(df: pd.DataFrame, reference: pd.DataFrame, parents: dict, legal_file: Path):
    lookup = {(r.province,r.region):r.region_code for r in reference.itertuples()}
    code_names = reference.set_index("region_code")["region"].to_dict()
    words = defaultdict(set)
    legal = pd.read_csv(legal_file, sep="\t", encoding="cp949", dtype=str, keep_default_na=False)
    for row in legal.to_dict("records"):
        parts = row["법정동명"].split()
        prefix = row["법정동코드"][:5]
        if prefix in parents and len(parts) >= 3:
            words[(parts[0],parts[-1])].add(parents[prefix])

    def address_code(address):
        tokens = address.split()
        if not tokens:
            return set()
        province = PROVINCES.get(tokens[0], tokens[0])
        if province == "세종특별자치시":
            return {lookup[(province,province)]}
        if len(tokens) < 2:
            return set()
        region = tokens[1]
        if province == "전남광주통합특별시":
            province = "광주광역시" if region in {"동구","서구","남구","북구","광산구"} else "전라남도"
        if province == "경상북도" and region == "군위군":
            province = "대구광역시"
        if (province,region) in lookup:
            return {lookup[(province,region)]}
        candidates = set()
        for word in re.findall(r"[가-힣]+[0-9]*[가-힣]*", address):
            candidates.update(words.get((province,word),set()))
        if province == "인천광역시" and region in INCHEON_PREDECESSORS:
            allowed = {lookup[(province,name)] for name in INCHEON_PREDECESSORS[region]}
            candidates &= allowed
            if not candidates and len(allowed) == 1:
                candidates = allowed
        return candidates

    codes, methods = [], []
    for row in df.itertuples(index=False, name=None):
        road = address_code(row[df.columns.get_loc("도로명주소")])
        land = address_code(row[df.columns.get_loc("지번주소")])
        candidates = road | land
        if len(candidates) == 1:
            codes.append(next(iter(candidates)))
            methods.append("address" if road else "land_address")
        else:
            codes.append("")
            methods.append("conflict" if candidates else "unmatched")
    result = df.copy()
    result["region_code"] = codes
    result["region"] = result["region_code"].map(code_names).fillna("")
    result["region_link_method"] = methods
    print(f"[CHECK] 지역 미확인: {result.region_code.eq('').sum()}건")
    return result
