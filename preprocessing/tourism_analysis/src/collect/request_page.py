import time
import requests

def request_page(
    start_date,
    end_date,
    page_no: int,
    service_key: str,
    url: str,
    num_of_rows: int,
):

    params = {
        "serviceKey": service_key,
        "numOfRows": num_of_rows,
        "pageNo": page_no,

        "MobileOS": "ETC",
        "MobileApp": "TourismAnalysis",

        "startYmd": start_date,
        "endYmd": end_date,

        "_type": "json",
    }

    for attempt in range(3):

        try:

            response = requests.get(
                url,
                params=params,
                timeout=30
            )

            response.raise_for_status()

            data = response.json()

            header = data["response"]["header"]

            if header["resultCode"] != "0000":
                raise RuntimeError(
                    f"API 오류 "
                    f"{header['resultCode']} : "
                    f"{header['resultMsg']}"
                )

            return data["response"]["body"]

        except (
            requests.RequestException,
            ValueError,
            KeyError
        ) as error:

            print(
                f"요청 실패 "
                f"({attempt + 1}/3): {type(error).__name__}"
            )

            time.sleep(2)

    raise RuntimeError(
        f"{start_date} ~ {end_date} "
        f"page {page_no} 요청 실패"
    )
