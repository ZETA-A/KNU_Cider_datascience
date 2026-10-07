import csv
import io
import zipfile

import requests


def download_codes(url: str):
    response = requests.post(url, data={"codeseId": "법정동코드"}, timeout=60)
    response.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        data = archive.read("법정동코드 전체자료.txt")
    text = data.decode("cp949")
    if not text.startswith("법정동코드\t법정동명\t폐지여부"):
        raise ValueError("공식 코드표 형식 변경")
    rows = list(csv.DictReader(io.StringIO(text), delimiter="\t"))
    codes = set()
    for row in rows:
        parts = row["법정동명"].split()
        is_region = len(parts) == 2 or row["법정동명"] == "세종특별자치시" or (
            len(parts) == 3 and parts[1].endswith("시") and parts[2].endswith("구")
        )
        if row["법정동코드"].endswith("00000") and is_region:
            codes.add(row["법정동코드"])
    if not codes:
        raise ValueError("시군구 코드가 비어 있습니다.")
    return data, sorted(codes)
