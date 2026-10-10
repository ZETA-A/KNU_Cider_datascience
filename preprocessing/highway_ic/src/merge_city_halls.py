
import pandas as pd
import geopandas as gpd
import admdongkor as adk

# 파일 경로
base = "preprocessing/highway_ic/data"
region_base = "preprocessing/region_code/data/processed"

# 전국 229개 지역 코드
regions_229 = pd.read_csv(
    f"{region_base}/region_codes.csv",
    dtype={"region_code": str},
    encoding="utf-8-sig"
)

crosswalk = pd.read_csv(
    f"{region_base}/region_crosswalk.csv",
    dtype={"source_region_code": str, "region_code": str},
    encoding="utf-8-sig"
)

# 기존 OSM 청사 후보
halls = gpd.read_file(f"{base}/raw/city_halls_extended.geojson")

halls = halls[
    halls["name"].fillna("").str.contains("시청|군청|구청")
].copy()

# 행정구역 경계와 연결
regions = adk.get("20251231", "sgg")
halls = halls.to_crs(regions.crs)

joined = gpd.sjoin(
    halls,
    regions[["sggcd", "geometry"]],
    how="left",
    predicate="within"
)

joined["sggcd"] = joined["sggcd"].astype("string").str.zfill(5)

joined = joined.merge(
    crosswalk[["source_region_code", "region_code"]],
    left_on="sggcd",
    right_on="source_region_code",
    how="left"
)

# 지역명 연결
joined = joined.merge(
    regions_229[["region_code", "province", "region"]],
    on="region_code",
    how="left"
)

# 지역명과 정확히 일치하는 청사 후보
joined["expected_name"] = joined["region"] + "청"

exact = joined[
    joined["name"].fillna("").str.strip()
    == joined["expected_name"]
].copy()

# 지역명과 다르게 등록된 청사 후보
special_names = {
    ("부산광역시", "동구"): "부산 동구청",
    ("광주광역시", "서구"): "광주광역시 서구청",
    ("울산광역시", "중구"): "울산 중구청",
    ("인천광역시", "서구"): "인천광역시 서구청",
    ("경기도", "남양주시"): "남양주시청제1청사",
    ("경기도", "하남시"): "하남시청(본관)",
    ("경기도", "가평군"): "가평군청 제1청사",
    ("전라남도", "여수시"): "여수시청 본청",
}

special_parts = []

for (province, region), hall_name in special_names.items():
    matched = joined[
        (joined["province"] == province)
        & (joined["region"] == region)
        & (joined["name"].str.strip() == hall_name)
    ]
    special_parts.append(matched)

special = pd.concat(special_parts, ignore_index=True)

# 옹진군청은 미추홀구에 있어 이름으로 별도 연결
ongjin_code = regions_229.loc[
    (regions_229["province"] == "인천광역시")
    & (regions_229["region"] == "옹진군"),
    "region_code"
].iloc[0]

ongjin = joined[joined["name"] == "옹진군청"].copy()
ongjin["region_code"] = ongjin_code
ongjin["province"] = "인천광역시"
ongjin["region"] = "옹진군"

# 기존 후보 합치기
osm = pd.concat([exact, special, ongjin], ignore_index=True)

# 지역별 청사 후보 중복 확인
duplicates = osm[
    osm.duplicated(subset=["region_code"], keep=False)
]

print("\n중복 청사 후보:")
print(
    duplicates[
        ["province", "region", "name"]
    ].to_string(index=False)
)

# 중복 후보 간 거리 확인
duplicates_geo = gpd.GeoDataFrame(
    duplicates,
    geometry="geometry",
    crs=regions.crs
)

print("\n후보 간 거리가 100m를 초과하는 지역:")

for region_code, group in duplicates_geo.groupby("region_code"):
    if len(group) < 2:
        continue

    max_distance = 0

    for i in range(len(group)):
        for j in range(i + 1, len(group)):
            distance = group.geometry.iloc[i].distance(
                group.geometry.iloc[j]
            )
            max_distance = max(max_distance, distance)

    if max_distance > 100:
        print(
            group["province"].iloc[0],
            group["region"].iloc[0],
            round(max_distance, 1),
            "m"
        )

# 같은 지역에 여러 후보가 있으면 우선 첫 번째 선택
osm = osm.drop_duplicates(subset=["region_code"], keep="first")

# 위도·경도로 변환
osm = gpd.GeoDataFrame(osm, geometry="geometry", crs=regions.crs)
osm = osm.to_crs("EPSG:4326")

osm["latitude"] = osm.geometry.y
osm["longitude"] = osm.geometry.x
osm["source"] = "OpenStreetMap"

osm = osm[
    ["region_code", "province", "region", "name",
     "latitude", "longitude", "source"]
].rename(columns={"name": "hall_name"})

# 수동 확인한 청사 좌표
manual = pd.read_csv(
    f"{base}/raw/manual_city_halls.csv",
    encoding="utf-8-sig"
)

manual = manual.merge(
    regions_229[["region_code", "province", "region"]],
    on=["province", "region"],
    how="left"
)

if manual["region_code"].isna().any():
    raise ValueError("수동 청사 좌표의 지역 코드 연결 실패")

manual = manual[
    ["region_code", "province", "region", "hall_name",
     "latitude", "longitude", "source"]
]

# 수동 좌표 우선 적용
combined = pd.concat([manual, osm], ignore_index=True)
combined = combined.drop_duplicates(subset=["region_code"], keep="first")

# 229개 지역에 맞춰 정렬
result = regions_229[["region_code", "province", "region"]].merge(
    combined[
        ["region_code", "hall_name", "latitude", "longitude", "source"]
    ],
    on="region_code",
    how="left"
)

print("전체 지역 수:", len(result))
print("청사 좌표 확보:", result["latitude"].notna().sum())
print("청사 좌표 누락:", result["latitude"].isna().sum())
print("중복 지역 코드:", result["region_code"].duplicated().sum())

# 좌표가 누락된 지역 출력
print("\n좌표가 누락된 지역:")
print(
    result[result["latitude"].isna()][
        ["province", "region"]
    ].to_string(index=False)
)

# 검증 전 결과를 별도 파일로 저장
result.to_csv(
    f"{base}/processed/city_halls_coordinates_draft.csv",
    index=False,
    encoding="utf-8-sig"
)

# 청사 좌표가 실제 담당 행정구역 안에 있는지 확인
hall_points = gpd.GeoDataFrame(
    result.copy(),
    geometry=gpd.points_from_xy(
        result["longitude"],
        result["latitude"]
    ),
    crs="EPSG:4326"
).to_crs(regions.crs)

# 지역별 행정구역 경계 만들기
boundaries = regions[["sggcd", "geometry"]].merge(
    crosswalk[["source_region_code", "region_code"]],
    left_on="sggcd",
    right_on="source_region_code",
    how="left"
)

boundaries = boundaries.dissolve(by="region_code")

# 청사가 해당 지역 안에 있는지 확인
hall_points = hall_points.merge(
    boundaries[["geometry"]].rename(
        columns={"geometry": "region_geometry"}
    ),
    left_on="region_code",
    right_index=True,
    how="left"
)

hall_points["inside_region"] = hall_points.apply(
    lambda row: (
        row["region_geometry"].covers(row["geometry"])
        if row["region_geometry"] is not None
        else False
    ),
    axis=1
)

outside = hall_points[~hall_points["inside_region"]]

print("\n행정구역 밖에 위치한 청사:", len(outside))
print(
    outside[
        ["province", "region", "hall_name", "latitude", "longitude"]
    ].to_string(index=False)
)

