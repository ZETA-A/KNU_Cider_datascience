import io
import re
import zipfile
from collections import defaultdict
from pathlib import Path

import pandas as pd

SIDO = {
    "11": "서울", "26": "부산", "27": "대구", "28": "인천", "29": "광주",
    "30": "대전", "31": "울산", "36": "세종", "41": "경기", "42": "강원",
    "43": "충북", "44": "충남", "45": "전북", "46": "전남", "47": "경북",
    "48": "경남", "50": "제주",
}


def find_total(df: pd.DataFrame):
    for r in range(df.shape[0]):
        for c in range(df.shape[1]):
            if str(df.iat[r, c]).strip() == "합계":
                return r, c
    raise ValueError("'합계' 행을 찾지 못했습니다.")


def extract_sido(df: pd.DataFrame, province: str) -> list[dict]:
    row, col = find_total(df)

    cities = defaultdict(float)
    records = []
    for i in range(row + 1, df.shape[0]):
        name = df.iat[i, col]
        if pd.isna(name) or str(name).strip() == "":
            break
        name = str(name).strip()

        if name.endswith("(계)"):
            continue

        try:
            area = float(str(df.iat[i, col + 1]).replace(",", ""))
        except ValueError:
            continue

        district = re.match(r"^(.+시)(.+구)$", name.replace(" ", ""))
        if district:
            cities[district.group(1)] += area
        else:
            records.append({"source_province": province, "source_region": name, "area_m2": area})

    for city, area in cities.items():
        records.append({"source_province": province, "source_region": city, "area_m2": area})
    return records


def load_land(zip_path: Path) -> pd.DataFrame:
    archive = zipfile.ZipFile(zip_path)

    records = []
    for name in archive.namelist():
        if name[:2] in SIDO and "(도표)" in name:
            df = pd.read_excel(
                io.BytesIO(archive.read(name)),
                sheet_name=0,
                header=None,
                dtype=str,
            )
            records.extend(extract_sido(df, SIDO[name[:2]]))

    result = pd.DataFrame(records)
    print(f"[LOAD] 시군구 면적 행: {len(result)}")
    return result
