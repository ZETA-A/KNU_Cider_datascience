import re

import pandas as pd


def build_region_crosswalk(codes: pd.DataFrame):
    fields = ["lDongRegnCd", "lDongRegnNm", "lDongSignguCd", "lDongSignguNm"]
    if not set(fields).issubset(codes.columns):
        raise ValueError("법정동 코드표 필드가 누락되었습니다.")
    if codes.duplicated(["lDongRegnCd", "lDongSignguCd"]).any():
        raise ValueError("법정동 코드표에 중복이 있습니다.")

    rows = []
    for row in codes.to_dict("records"):
        province = row["lDongRegnCd"]
        district = row["lDongSignguCd"]
        if province == district == "36110" and row["lDongSignguNm"] == "세종특별자치시":
            source = "36110"
        elif re.fullmatch(r"[0-9]{2}", province) and re.fullmatch(r"[0-9]{3}", district):
            source = province + district
        else:
            raise ValueError("확인되지 않은 법정동 코드 형식입니다.")
        rows.append({**row, "source_region_code": source})

    crosswalk = pd.DataFrame(rows)
    crosswalk["region_code"] = crosswalk["source_region_code"]
    crosswalk["region"] = crosswalk["lDongSignguNm"]
    merged = 0

    for index, row in crosswalk.iterrows():
        if re.fullmatch(r".+시\s+.+구", row["lDongSignguNm"]):
            parent = row["lDongSignguNm"].split()[0]
            candidates = crosswalk.loc[
                crosswalk["lDongRegnCd"].eq(row["lDongRegnCd"])
                & crosswalk["lDongSignguNm"].eq(parent)
            ]
            if len(candidates) != 1:
                raise ValueError(f"일반구 상위 시 연결 실패: {row['lDongSignguNm']}")
            crosswalk.loc[index, ["region_code", "region"]] = candidates.iloc[0][["region_code", "region"]].values
            merged += 1

    regions = crosswalk[["region_code", "region"]].drop_duplicates()
    print(f"[FILTER] 일반구 상위 시 합산: {merged}개")
    print(f"[FILTER] 최종 지역 수: {len(regions)}개")
    return crosswalk, regions


def match_regions(df: pd.DataFrame, crosswalk: pd.DataFrame) -> pd.DataFrame:
    result = df.merge(
        crosswalk[["lDongRegnCd", "lDongSignguCd", "region_code", "region"]],
        on=["lDongRegnCd", "lDongSignguCd"],
        how="left",
        validate="many_to_one",
    )

    result["region_link_method"] = "legal_code"
    missing = result["region_code"].isna() | result["region_code"].eq("")
    result.loc[missing, "region_link_method"] = "unmatched"

    if "addr1" not in result.columns:
        return result

    for index, row in result.loc[missing].iterrows():
        address = str(row["addr1"]).strip()
        candidates = crosswalk.loc[
            crosswalk.apply(
                lambda region: address.startswith(
                    region["lDongRegnNm"] + " " + region["lDongSignguNm"] + " "
                ),
                axis=1,
            )
        ]
        destinations = candidates[["region_code", "region"]].drop_duplicates()
        if len(destinations) == 1:
            result.loc[index, ["region_code", "region"]] = destinations.iloc[0].values
            result.loc[index, "region_link_method"] = "exact_address_code_table"

    recovered = result["region_link_method"].eq("exact_address_code_table").sum()
    print(f"[FILTER] 주소·공식 지역명 일치로 지역 연결: {recovered}개")
    return result
