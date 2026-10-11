import geopandas as gpd
import admdongkor as adk

import pandas as pd


file_path = "preprocessing/highway_ic/data/raw/ETC_AI_05_02_915616.csv"

df = pd.read_csv(file_path, encoding="cp949")

df.columns = df.columns.str.strip()

print(df.head())
print(df.columns.tolist())
print("전체 데이터 개수:", len(df))


ic = df[df["IC/JC명"].str.endswith("IC", na=False)].copy()


ic = ic.drop(columns=["Unnamed: 6"])

ic = ic.rename(columns={
    "IC/JC코드": "IC코드",
    "IC/JC명": "IC명"
})

print("IC 개수:", len(ic))
print(ic.head())


print("중복 IC 코드:", ic["IC코드"].duplicated().sum())


print("좌표 결측값:", ic[["X좌표값", "Y좌표값"]].isna().sum())


regions = adk.get("20251231", "sgg")


ic_geo = gpd.GeoDataFrame(
    ic,
    geometry=gpd.points_from_xy(ic["X좌표값"], ic["Y좌표값"]),
    crs="EPSG:4326"
)


ic_geo = ic_geo.to_crs(regions.crs)


ic_regions = gpd.sjoin(
    ic_geo,
    regions[["sggcd", "sggnm", "geometry"]],
    how="left",
    predicate="within"
)

print("전체 IC:", len(ic_regions))
print("지역 연결 성공:", ic_regions["sggcd"].notna().sum())
print("지역 연결 실패:", ic_regions["sggcd"].isna().sum())


code_path = "preprocessing/region_code/data/processed/region_crosswalk.csv"

crosswalk = pd.read_csv(
    code_path,
    dtype={"source_region_code": str, "region_code": str},
    encoding="utf-8-sig"
)


ic_regions["sggcd"] = ic_regions["sggcd"].astype(str).str.zfill(5)

ic_regions = ic_regions.merge(
    crosswalk[["source_region_code", "region_code"]],
    left_on="sggcd",
    right_on="source_region_code",
    how="left"
)

print("지역 코드 연결 실패:", ic_regions["region_code"].isna().sum())


ic_count = ic_regions.groupby("region_code").size().reset_index(name="ic_count")

print(ic_count.head())


regions_229 = pd.read_csv(
    "preprocessing/region_code/data/processed/region_codes.csv",
    dtype={"region_code": str},
    encoding="utf-8-sig"
)


result = regions_229.merge(
    ic_count,
    on="region_code",
    how="left"
)


result["ic_count"] = result["ic_count"].fillna(0).astype(int)

print("전체 지역 수:", len(result))
print("IC 개수 합계:", result["ic_count"].sum())
print("IC가 없는 지역 수:", (result["ic_count"] == 0).sum())
print("지역 코드 중복:", result["region_code"].duplicated().sum())



nearest_ic = pd.read_csv(
    "preprocessing/highway_ic/data/processed/nearest_ic_distance.csv",
    dtype={"region_code": str},
    encoding="utf-8-sig"
)


result = result.merge(
    nearest_ic[["region_code", "nearest_ic_name", "nearest_ic_km"]],
    on="region_code",
    how="left",
    validate="one_to_one"
)


print("\n최종 교통 접근성 데이터 검증")
print("전체 지역 수:", len(result))
print("IC 개수 합계:", result["ic_count"].sum())
print("IC가 없는 지역 수:", (result["ic_count"] == 0).sum())
print("최근접 IC 거리 결측값:", result["nearest_ic_km"].isna().sum())
print("지역 코드 중복:", result["region_code"].duplicated().sum())


result = result[
    ["region_code", "province", "region",
     "ic_count", "nearest_ic_name", "nearest_ic_km"]
]


result.to_csv(
    "preprocessing/highway_ic/data/processed/highway_ic_accessibility.csv",
    index=False,
    encoding="utf-8-sig"
)

print("\n최종 CSV 저장 완료")
print(result.head())
