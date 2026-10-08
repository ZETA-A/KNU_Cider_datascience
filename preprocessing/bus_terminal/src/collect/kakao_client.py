import json
import time
from pathlib import Path

import requests

from preprocess.regions import canon_sido

KEYWORD_URL = "https://dapi.kakao.com/v2/local/search/keyword.json"
REGION_URL = "https://dapi.kakao.com/v2/local/geo/coord2regioncode.json"


class CachedKakao:
    def __init__(
        self,
        rest_key: str,
        cache_path: Path,
        pause: float = 0.05,
    ):
        self.headers = {"Authorization": f"KakaoAK {rest_key}"}
        self.cache_path = Path(cache_path)
        self.pause = pause
        self.cache = {}

        if self.cache_path.exists():
            self.cache = json.loads(self.cache_path.read_text(encoding="utf-8"))

    def save(self) -> None:
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        self.cache_path.write_text(
            json.dumps(self.cache, ensure_ascii=False),
            encoding="utf-8",
        )

    def get(self, url: str, params: dict) -> dict:
        key = url + "?" + json.dumps(params, ensure_ascii=False, sort_keys=True)
        if key in self.cache:
            return self.cache[key]

        for _ in range(4):
            response = requests.get(url, headers=self.headers, params=params, timeout=15)

            if response.status_code == 200:
                data = response.json()
                self.cache[key] = data
                time.sleep(self.pause)
                return data

            if response.status_code == 429:
                time.sleep(1.0)
                continue

            response.raise_for_status()

        self.cache[key] = {}
        return {}

    def keyword(self, query: str, size: int = 15, page: int = 1) -> dict:
        return self.get(KEYWORD_URL, {"query": query, "size": size, "page": page})


def resolve_region(
    kakao: CachedKakao,
    x,
    y,
    code_to_name,
    name_to_code,
    sido_name_to_code,
):
    documents = kakao.get(REGION_URL, {"x": x, "y": y}).get("documents", [])
    legal = next((d for d in documents if d.get("region_type") == "B"), None)
    if not legal:
        return None, None

    sigungu_code = legal["code"][:5]
    if sigungu_code in code_to_name:
        return sigungu_code, code_to_name[sigungu_code]

    tokens = legal["region_2depth_name"].split()
    if len(tokens) == 2 and tokens[0] in name_to_code:
        return name_to_code[tokens[0]], tokens[0]

    sido = canon_sido(legal["region_1depth_name"], legal["region_2depth_name"])
    key = (sido, legal["region_2depth_name"])
    if key in sido_name_to_code:
        return sido_name_to_code[key], code_to_name[sido_name_to_code[key]]

    return None, None
