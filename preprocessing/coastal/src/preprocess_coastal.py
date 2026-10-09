import pandas as pd
from pathlib import Path

raw_folder = Path("preprocessing/coastal/data/raw")

file_path = list(raw_folder.glob("*.csv"))[0]

df = pd.read_csv(file_path, encoding="cp949")

df.columns = df.columns.str.strip()

print(df.head())
print(df.columns)
print("데이터 개수:", len(df))
# 공통 지역 코드 데이터 불러오기
code_folder = Path("preprocessing/region_code/data/processed")

regions = pd.read_csv(
    code_folder / "region_codes.csv",
    dtype={"region_code": str},
    encoding="utf-8-sig"
)

crosswalk = pd.read_csv(
    code_folder / "region_crosswalk.csv",
    dtype={"source_region_code": str, "region_code": str},
    encoding="utf-8-sig"
)

#데이터 개수와 컬럼 확인
print("기준 지역 개수:", len(regions))
print("연결표 개수:", len(crosswalk))
print(regions.head())
print(crosswalk.head())

# 해안선 원본의 지역명을 공통 지역 코드에 연결
print("원본 컬럼:", df.columns.tolist())
print("연결표 컬럼:", crosswalk.columns.tolist())

coastal = df.merge(
    crosswalk,
    left_on=["지자체", "시군구"],
    right_on=["province", "source_region"],
    how="left"
)

# 지역 코드가 연결되지 않은 데이터 확인
missing = coastal[coastal["region_code"].isna()]

print("연결되지 않은 지역:", len(missing))
print(missing[["지자체", "시군구", "합계"]])

# 연결된 지역 중 해안선 길이가 0보다 큰 곳
coastal = coastal[coastal["region_code"].notna()]
coastal = coastal[coastal["합계"] > 0]

# 같은 지역 코드가 여러 번 나오면 하나로 정리
coastal = coastal.drop_duplicates(subset=["region_code"])

# 전국 229개 지역을 기준으로 병합
result = regions.merge(
    coastal[["region_code"]],
    on="region_code",
    how="left",
    indicator=True
)

# 해안선 데이터에 존재하면 1, 없으면 0
result["is_coastal"] = (result["_merge"] == "both").astype(int)
result = result.drop(columns=["_merge"])

print("최종 지역 수:", len(result))
print("해안 지역 수:", result["is_coastal"].sum())
print("비해안 지역 수:", (result["is_coastal"] == 0).sum())

# 결과 저장
save_path = Path("preprocessing/coastal/data/processed/coastal.csv")

result.to_csv(save_path, index=False, encoding="utf-8-sig")

print("저장 완료:", save_path)


print("지역 코드 중복:", result["region_code"].duplicated().sum())
print("해안 여부 결측값:", result["is_coastal"].isna().sum())
print("지역 코드 결측값:", result["region_code"].isna().sum())
