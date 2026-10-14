import os
import requests

BASE_URL = "https://apis.data.go.kr/1613000/TrainInfo"


class QuotaExceeded(Exception):
    pass


class TAGOAPIClient:

    def __init__(self, api_key: str):
        if not api_key:
            raise RuntimeError("")
        self.api_key = api_key

    def _get(self, operation: str, **params):
        params = {"serviceKey": self.api_key, "_type": "json", **params}
        r = requests.get(f"{BASE_URL}/{operation}", params=params, timeout=15)
        if "LIMITED_NUMBER_OF_SERVICE_REQUESTS" in r.text:
            raise QuotaExceeded(r.text[:300])
        r.raise_for_status()
        return r.json()

    def get_city_codes(self):
        return self._get("GetCtyCodeList")

    def get_stations_by_city(self, city_code, page_no=1, num_of_rows=100):
        return self._get("GetCtyAcctoTrainSttnList", cityCode=city_code,
                         pageNo=page_no, numOfRows=num_of_rows)

    def get_train_schedule(self, dep_place_id, arr_place_id, dep_pland_time,
                           page_no=1, num_of_rows=100):
        return self._get("GetStrtpntAlocFndTrainInfo", depPlaceId=dep_place_id,
                         arrPlaceId=arr_place_id, depPlandTime=dep_pland_time,
                         pageNo=page_no, numOfRows=num_of_rows)