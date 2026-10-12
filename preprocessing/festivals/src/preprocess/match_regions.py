import re

import pandas as pd

from preprocess.clean_data import EMPTY_VALUES


def find_region(codes: pd.DataFrame, province: str, region: str):
    if province == "세종특별자치시":
        region = province
    if region in EMPTY_VALUES:
        return None
    region = re.sub(r"\s*\([^)]*\)\s*$", "", region).strip()
    region = region.split()[0] if "시 " in region and region.endswith("구") else region
    if province == "경상북도" and region == "군위군":
        province = "대구광역시"
    candidates = codes.loc[codes["province"].eq(province) & codes["region"].eq(region)]
    candidates = candidates[["province", "region", "region_code"]].drop_duplicates()
    return candidates.iloc[0].to_dict() if len(candidates) == 1 else None


def match_regions(df: pd.DataFrame, codes: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    matches = []
    for row in df.itertuples():
        primary = find_region(codes, row.source_province, row.source_region)
        venue_province = row.venue_province or row.source_province
        venue = find_region(codes, venue_province, row.venue_region)
        if primary and venue and primary["region_code"] != venue["region_code"]:
            match, method = None, "region_conflict"
        elif primary:
            match, method = primary, "municipality_name"
        elif venue:
            match, method = venue, "venue_region"
        else:
            mentioned = set()
            for name in codes.loc[codes["province"].eq(row.source_province), "region"].unique():
                if re.search(r"(?<![가-힣])" + re.escape(name) + r"(?![가-힣])", row.venue):
                    candidate = find_region(codes, row.source_province, name)
                    if candidate:
                        mentioned.add((candidate["province"], candidate["region"], candidate["region_code"]))
            if len(mentioned) == 1:
                province, region, code = mentioned.pop()
                match = {"province": province, "region": region, "region_code": code}
                method = "explicit_venue_region_name"
            else:
                match, method = None, "unmatched"
        matches.append({
            "province": match["province"] if match else row.source_province,
            "region": match["region"] if match else "",
            "region_code": match["region_code"] if match else "",
            "region_link_method": method,
            "region_reference_date": codes["reference_date"].iloc[0],
        })
    for column in matches[0]:
        df[column] = [row[column] for row in matches]
    print(f"[CHECK] 지역 연결: {df['region_code'].ne('').sum():,}건")
    print(f"[CHECK] 지역 미확인·충돌: {df['region_code'].eq('').sum():,}건")
    return df
