import pandas as pd

from collect.get_month_range import get_month_range
from collect.request_page import request_page


def collect_month(
    year: int,
    month: int,
    service_key: str,
    url: str,
    num_of_rows: int,
) -> pd.DataFrame:

    start_date, end_date = get_month_range(year, month)
    records = []
    page_no = 1

    while True:
        body = request_page(
            start_date,
            end_date,
            page_no,
            service_key,
            url,
            num_of_rows,
        )

        items = body.get("items") or {}
        page_items = items.get("item", []) if isinstance(items, dict) else []

        if isinstance(page_items, dict):
            page_items = [page_items]

        if not page_items:
            break

        records.extend(page_items)

        if page_no * num_of_rows >= int(body["totalCount"]):
            break

        page_no += 1

    if len(records) != int(body["totalCount"]):
        raise ValueError(f"{year}-{month:02d}: 전체 페이지 수집 건수 불일치")
    if not records:
        raise ValueError(f"{year}-{month:02d}: 방문자 응답이 비어 있습니다.")
    return pd.DataFrame(records)
