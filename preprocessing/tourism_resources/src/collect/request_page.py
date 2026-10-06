import time
from urllib.parse import unquote

import requests


def request_page(
    operation: str,
    page_no: int,
    service_key: str,
    url: str,
    num_of_rows: int,
    **filters,
):
    params = {
        "serviceKey": unquote(service_key),
        "numOfRows": num_of_rows,
        "pageNo": page_no,
        "MobileOS": "ETC",
        "MobileApp": "TourismResources",
        "_type": "json",
        **filters,
    }

    for attempt in range(3):
        try:
            response = requests.get(
                f"{url}/{operation}",
                params=params,
                timeout=30,
            )

            for error in [
                "SERVICE_ACCESS_DENIED_ERROR",
                "SERVICE_KEY_IS_NOT_REGISTERED_ERROR",
                "PERMISSION_DENIED",
                "DEADLINE_HAS_EXPIRED_ERROR",
                "LIMITED_NUMBER_OF_SERVICE_REQUESTS_EXCEEDS_ERROR",
            ]:
                if error in response.text:
                    raise RuntimeError(f"API 오류: {error}")

            response.raise_for_status()
            data = response.json()
            code = str(data["response"]["header"]["resultCode"])

            if code not in {"0000", "00"}:
                if code in {"01", "05", "23"} and attempt < 2:
                    print(f"요청 실패 ({attempt + 1}/3): API 오류 {code}")
                    time.sleep(2)
                    continue
                raise RuntimeError(f"API 오류 코드: {code}")

            return data

        except (requests.RequestException, ValueError, KeyError, TypeError):
            print(f"요청 실패 ({attempt + 1}/3): {operation} page {page_no}")
            if attempt < 2:
                time.sleep(2)

    raise RuntimeError(f"{operation} page {page_no} 요청 실패") from None
