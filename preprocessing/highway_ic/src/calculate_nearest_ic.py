
import pandas as pd
import numpy as np

# 파일 경로
base = "preprocessing/highway_ic/data"

# IC 원본 데이터 불러오기
ic = pd.read_csv(
    f"{base}/raw/ETC_AI_05_02_915616.csv",
    encoding="cp949"
)

ic.columns = ic.columns.str.strip()

# 고속도로 IC만 추출 (JC 제외)
ic = ic[
    ic["IC/JC명"].str.endswith("IC", na=False)
].copy()

# 시군구청 좌표 불러오기
halls = pd.read_csv(
    f"{base}/processed/city_halls_coordinates_draft.csv",
    dtype={"region_code": str},
    encoding="utf-8-sig"
)

# Haversine 공식: 두 좌표 사이의 직선거리(km)
def haversine(lat1, lon1, lat2, lon2):
    radius = 6371.0088

    lat1 = np.radians(lat1)
    lon1 = np.radians(lon1)
    lat2 = np.radians(lat2)
    lon2 = np.radians(lon2)

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        np.sin(dlat / 2) ** 2
        + np.cos(lat1) * np.cos(lat2)
        * np.sin(dlon / 2) ** 2
    )

    return 2 * radius * np.arcsin(np.sqrt(np.clip(a, 0, 1)))


# 각 시군구청에서 가장 가까운 IC 거리 계산
results = []

for _, hall in halls.iterrows():
    distances = haversine(
        hall["latitude"],
        hall["longitude"],
        ic["Y좌표값"].to_numpy(),
        ic["X좌표값"].to_numpy()
    )

    nearest_index = np.argmin(distances)
    nearest_ic = ic.iloc[nearest_index]

    results.append({
        "region_code": hall["region_code"],
        "province": hall["province"],
        "region": hall["region"],
        "nearest_ic_name": nearest_ic["IC/JC명"],
        "nearest_ic_km": round(float(distances[nearest_index]), 3)
    })

result = pd.DataFrame(results)

# 결과 검증
print("전체 지역 수:", len(result))
print("거리 결측값:", result["nearest_ic_km"].isna().sum())
print("지역 코드 중복:", result["region_code"].duplicated().sum())
print("최소 거리(km):", result["nearest_ic_km"].min())
print("최대 거리(km):", result["nearest_ic_km"].max())

print("\n최근접 IC 거리가 먼 지역 TOP 10:")
print(
    result.sort_values(
        "nearest_ic_km", ascending=False
    ).head(10).to_string(index=False)
)

# 결과 저장
result.to_csv(
    f"{base}/processed/nearest_ic_distance.csv",
    index=False,
    encoding="utf-8-sig"
)
