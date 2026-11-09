
import os
import time
from datetime import datetime
from pathlib import Path

import pandas as pd
import requests
from dotenv import load_dotenv

BASE = Path("preprocessing/seoul_driving_time")
INPUT = BASE / "data/raw/city_halls_coordinates.csv"
OUTPUT = BASE / "data/processed/seoul_driving_time_ors.csv"

load_dotenv(BASE.parent / ".env")
API_KEY = os.getenv("ORS_API_KEY")

if not API_KEY:
    raise ValueError("ORS API 키를 찾지 못했습니다.")

SEOUL = "126.9784,37.5666"

URL = "https://api.heigit.org/openrouteservice/v2/directions/driving-car"
HEADERS = {"Authorization": API_KEY}

halls = pd.read_csv(
    INPUT,
    dtype={"region_code": str},
    encoding="utf-8-sig"
)

if len(halls) != 229:
    raise ValueError(f"지역 수가 229개가 아닙니다: {len(halls)}개")

if halls["region_code"].duplicated().any():
    raise ValueError("중복된 시군구 코드가 있습니다.")

results = {}

if OUTPUT.exists():
    previous = pd.read_csv(
        OUTPUT,
        dtype={"region_code": str},
        encoding="utf-8-sig"
    )

    for _, row in previous.iterrows():
        if row["status"] in ("success", "not_drivable"):
            results[row["region_code"]] = row.to_dict()

    print("기존 완료 지역:", len(results))

session = requests.Session()
session.headers.update(HEADERS)

OUTPUT.parent.mkdir(parents=True, exist_ok=True)


def save_results():
    df = pd.DataFrame(results.values())
    if not df.empty:
        df = df.sort_values("region_code")
        df.to_csv(OUTPUT, index=False, encoding="utf-8-sig")


for _, row in halls.iterrows():
    code = row["region_code"]
    province = row["province"]
    region = row["region"]

    if code in results:
        continue

    item = {
        "region_code": code,
        "province": province,
        "region": region,
        "driving_minutes": None,
        "driving_km": None,
        "status": "failed",
        "collected_at": None
    }

    if (
        province == "제주특별자치도"
        or (province == "경상북도" and region == "울릉군")
    ):
        item["status"] = "not_drivable"

    else:
        params = {
            "start": SEOUL,
            "end": f'{row["longitude"]},{row["latitude"]}'
        }

        try:
            response = session.get(
                URL,
                params=params,
                timeout=30
            )

            item["collected_at"] = (
                datetime.now()
                .astimezone()
                .isoformat(timespec="seconds")
            )

            if response.status_code == 429:
                print("API 요청 한도에 도달했습니다.")
                save_results()
                break

            response.raise_for_status()

            data = response.json()
            summary = data["features"][0]["properties"]["summary"]

            item["driving_minutes"] = round(
                summary["duration"] / 60, 1
            )
            item["driving_km"] = round(
                summary["distance"] / 1000, 2
            )
            item["status"] = "success"

        except (
            requests.RequestException,
            ValueError,
            KeyError,
            IndexError
        ) as error:
            print(region, "오류:", type(error).__name__)

        time.sleep(2)

    results[code] = item
    save_results()

    print(
        region,
        item["driving_minutes"],
        item["status"]
    )

result = pd.DataFrame(results.values())

print("\n처리한 지역 수:", len(result))
print("조회 성공:", (result["status"] == "success").sum())
print("조회 실패:", (result["status"] == "failed").sum())
print("육로 이동 불가:", (result["status"] == "not_drivable").sum())
print("저장 완료:", OUTPUT)
