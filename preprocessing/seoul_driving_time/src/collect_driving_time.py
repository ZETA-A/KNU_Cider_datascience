
import os
import time
from pathlib import Path
from datetime import datetime

import pandas as pd
import requests
from dotenv import load_dotenv

base = Path("preprocessing/seoul_driving_time")
load_dotenv(base / ".env")

api_key = os.getenv("KAKAO_REST_API_KEY")
if not api_key:
    raise ValueError("API 키를 찾지 못했습니다.")

halls = pd.read_csv(
    "preprocessing/seoul_driving_time/data/raw/city_halls_coordinates.csv",
    dtype={"region_code": str},
    encoding="utf-8-sig"
)

if len(halls) != 229 or halls["region_code"].duplicated().any():
    raise ValueError("시군구청 좌표 데이터를 확인해 주세요.")

url = "https://apis-navi.kakaomobility.com/v1/directions"
headers = {"Authorization": f"KakaoAK {api_key}"}
seoul = "126.9784,37.5666"

results = []
output = base / "data/processed/seoul_driving_time.csv"

TEST_LIMIT = 229

for _, row in halls.head(TEST_LIMIT).iterrows():
    province = row["province"]
    region = row["region"]

    item = {
        "region_code": row["region_code"],
        "province": province,
        "region": region,
        "driving_minutes": None,
        "driving_km": None,
        "status": "failed",
        "collected_at": None
    }

    if (province == "제주특별자치도"
            or (province == "경상북도" and region == "울릉군")):
        item["status"] = "not_drivable"
    else:
        params = {
            "origin": seoul,
            "destination": f'{row["longitude"]},{row["latitude"]}',
            "priority": "RECOMMEND",
            "summary": "true"
        }

        try:
            response = requests.get(
                url, headers=headers, params=params, timeout=20
            )
            item["collected_at"] = datetime.now().astimezone().isoformat(
                timespec="seconds"
            )

            if response.status_code == 429:
                print("API 요청 한도에 도달했습니다.")
                break

            response.raise_for_status()
            route = response.json()["routes"][0]

            if route["result_code"] == 0:
                summary = route["summary"]
                item["driving_minutes"] = round(summary["duration"] / 60, 1)
                item["driving_km"] = round(summary["distance"] / 1000, 2)
                item["status"] = "success"

        except (requests.RequestException, ValueError, KeyError, IndexError) as e:
            print(region, "오류:", type(e).__name__)

        time.sleep(0.5)

    results.append(item)
    print(region, item["driving_minutes"], item["status"])

result = pd.DataFrame(results)
result.to_csv(output, index=False, encoding="utf-8-sig")

print("\n처리한 지역 수:", len(result))
print("조회 성공:", (result["status"] == "success").sum())
print("저장 완료:", output)
