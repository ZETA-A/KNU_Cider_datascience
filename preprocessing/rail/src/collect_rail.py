import os
import hashlib
import json
import time
from datetime import datetime, timedelta
from pathlib import Path
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parents[2] / ".env")

import pandas as pd
import requests

from preprocess.station_addresses import add_station_addresses
from preprocess.map_regions import map_regions

SERVICE_KEY = os.environ.get("TRAIN_API_KEY")
BASE_URL = "https://apis.data.go.kr/1613000/TrainInfo"
SESSION = requests.Session()
BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
OUT_PATH = RAW_DIR / "station_rail_raw.csv"

TRAVEL_DATE = (datetime.now() + timedelta(days=1)).strftime("%Y%m%d")

TARGET_IDS = ["NAT010000", "NAT010032", "NATH30000"]

_printed_keys = False


class QuotaExceeded(Exception):
    pass


def call_api(endpoint, params):
    global _printed_keys
    params = {"serviceKey": SERVICE_KEY, "_type": "json", **params}
    query = {name: value for name, value in params.items() if name != "serviceKey"}
    fingerprint = hashlib.sha256(json.dumps(query, sort_keys=True).encode()).hexdigest()
    cache = RAW_DIR / "responses" / TRAVEL_DATE / f"{endpoint}_{fingerprint}.json"
    try:
        if cache.exists():
            res = json.loads(cache.read_text())["response"]
        else:
            for attempt in range(3):
                try:
                    r = SESSION.get(f"{BASE_URL}/{endpoint}", params=params, timeout=15)
                    if r.status_code in (429, 500, 502, 503, 504) and attempt < 2:
                        time.sleep(1)
                        continue
                    break
                except requests.RequestException:
                    if attempt == 2:
                        raise
                    time.sleep(1)
            if "LIMITED_NUMBER_OF_SERVICE_REQUESTS" in r.text or "returnReasonCode>22<" in r.text:
                raise QuotaExceeded("열차정보 서비스 호출 한도 초과")
            time.sleep(0.05)
            r.raise_for_status()
            res = r.json()
            if res.get("response", {}).get("header", {}).get("resultCode") == "00":
                cache.parent.mkdir(parents=True, exist_ok=True)
                cache.write_text(json.dumps({"request": {"endpoint": endpoint, "params": query},
                                             "collected_at": datetime.now().astimezone().isoformat(),
                                             "response": res}, ensure_ascii=False), encoding="utf-8")
        if "response" not in res:
            return False, []
        header = res["response"].get("header", {})
        if header.get("resultCode") != "00":
            return False, []
        body = res["response"].get("body", {})
        if not body or not body.get("items"):
            return True, []
        items = body["items"].get("item", [])
        if not items:
            return True, []
        items = items if isinstance(items, list) else [items]
        if not _printed_keys and endpoint == "GetStrtpntAlocFndTrainInfo" and items:
            print("[필드명 확인]", list(items[0].keys()))
            _printed_keys = True
        if endpoint == "GetStrtpntAlocFndTrainInfo" and int(params.get("pageNo", 1)) == 1:
            total = int(body.get("totalCount", len(items)))
            rows = int(params.get("numOfRows", 100))
            for page in range(2, (total + rows - 1) // rows + 1) if len(items) < total else []:
                ok, extra = call_api(endpoint, {**query, "pageNo": page})
                if not ok:
                    return False, []
                items.extend(extra)
            if len(items) != total:
                raise ValueError("열차 시간표 전체 페이지 건수 불일치")
        return True, items
    except QuotaExceeded:
        raise
    except Exception as e:
        print(f"[ERR] {endpoint}: {type(e).__name__}")
        return False, []


def norm(t):
    return {str(k).lower(): v for k, v in t.items()}


def is_ktx_srt(t):
    t_norm = norm(t)
    g = str(t_norm.get("traingradename", t_norm.get("vehiclekndnm", ""))).upper()
    code = str(t_norm.get("traingradecode", ""))
    return "KTX" in g or "SRT" in g or code in ["00", "02", "16", "38"]


def duration_min(t):
    t = norm(t)
    fmt = "%Y%m%d%H%M"
    dep = datetime.strptime(str(t["depplandtime"])[:12], fmt)
    arr = datetime.strptime(str(t["arrplandtime"])[:12], fmt)
    return int((arr - dep).total_seconds() // 60)


def fmt_duration(minutes):
    h, m = divmod(int(minutes), 60)
    if h and m:
        return f"{h}시간 {m}분"
    return f"{h}시간" if h else f"{m}분"


def collect_stations():
    ok, cities = call_api("GetCtyCodeList", {})
    if not ok:
        raise RuntimeError("도시코드 조회 실패")
    rows, seen = [], set()
    for c in cities:
        page = 1
        while True:
            ok, items = call_api("GetCtyAcctoTrainSttnList", {
                "cityCode": c["citycode"], "numOfRows": 100, "pageNo": page})
            if not ok:
                raise RuntimeError(f"{c['cityname']} 기차역 목록 조회 실패")
            if not items:
                break
            for it in items:
                if it["nodeid"] in seen:
                    continue
                seen.add(it["nodeid"])
                rows.append({
                    "지역": it.get("cityname", c["cityname"]),
                    "지역코드": c["citycode"],
                    "역이름": it["nodename"],
                    "역ID": it["nodeid"]
                })
            if len(items) < 100:
                break
            page += 1
    return rows


def main():
    if not SERVICE_KEY:
        raise RuntimeError("환경변수 TRAIN_API_KEY를 설정하세요.")
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    stations = collect_stations()
    print(f"역 {len(stations)}개 수집 / 열차 조회 시작 (날짜 {TRAVEL_DATE})")

    out_rows = []
    try:
        for i, st in enumerate(stations, 1):
            sid = st["역ID"]

            if sid in TARGET_IDS:
                out_rows.append({
                    "지역": st["지역"],
                    "지역코드": st["지역코드"],
                    "역이름": st["역이름"],
                    "KTX/SRT": True,
                    "소요시간": "기준역"
                })
                continue

            ktx_srt, all_ok, best = False, True, None
            for t in TARGET_IDS:
                for dep, arr in [(sid, t), (t, sid)]:
                    ok, trains = call_api("GetStrtpntAlocFndTrainInfo", {
                        "depPlaceId": dep, "arrPlaceId": arr,
                        "depPlandTime": TRAVEL_DATE, "numOfRows": 100, "pageNo": 1})
                    if not ok:
                        all_ok = False
                        continue
                    for tr in trains:
                        if is_ktx_srt(tr):
                            ktx_srt = True
                        try:
                            m = duration_min(tr)
                        except Exception:
                            continue
                        if m > 0 and (best is None or m < best):
                            best = m

            if ktx_srt:
                flag = True
            else:
                flag = False if all_ok else "조회실패"

            if best:
                duration = fmt_duration(best)
            else:
                duration = "직행없음" if all_ok else "조회실패"

            out_rows.append({
                "지역": st["지역"],
                "지역코드": st["지역코드"],
                "역이름": st["역이름"],
                "KTX/SRT": flag,
                "소요시간": duration
            })

            if i % 20 == 0:
                print(f"{i}/{len(stations)} 진행 중")
    except QuotaExceeded as e:
        print(f"[중단] 트래픽 한도 초과: {e}")
        for st in stations[len(out_rows):]:
            out_rows.append({
                "지역": st["지역"],
                "지역코드": st["지역코드"],
                "역이름": st["역이름"],
                "KTX/SRT": "조회실패",
                "소요시간": "조회실패"
            })

    df = pd.DataFrame(out_rows, columns=["지역", "지역코드", "역이름", "KTX/SRT", "소요시간"])
    address_path = RAW_DIR / "station_addresses.csv"
    if address_path.exists():
        df = map_regions(add_station_addresses(df, address_path))
    df.to_csv(OUT_PATH, index=False, encoding="utf-8-sig")
    print(df["KTX/SRT"].value_counts(dropna=False))
    print(f"저장: {OUT_PATH}")


if __name__ == "__main__":
    main()