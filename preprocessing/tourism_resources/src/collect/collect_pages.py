import json
from pathlib import Path

import pandas as pd

from collect.request_page import request_page


def collect_pages(
    operation: str,
    output_dir: Path,
    service_key: str,
    url: str,
    num_of_rows: int,
    **filters,
) -> pd.DataFrame:
    records = []
    page_no = 1
    expected_count = None

    output_dir.mkdir(parents=True, exist_ok=False)

    while True:
        data = request_page(
            operation,
            page_no,
            service_key,
            url,
            num_of_rows,
            **filters,
        )

        with (output_dir / f"page_{page_no:05d}.json").open("x", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=2)

        body = data["response"]["body"]
        total_count = int(body["totalCount"])
        actual_rows = int(body["numOfRows"])
        items = body.get("items") or {}
        page_items = items.get("item", []) if isinstance(items, dict) else []

        if isinstance(page_items, dict):
            page_items = [page_items]

        if (
            int(body["pageNo"]) != page_no
            or actual_rows <= 0
            or total_count < 0
            or (expected_count is not None and total_count != expected_count)
        ):
            raise ValueError("수집 도중 페이지 번호 또는 전체 건수가 변경되었습니다.")

        expected_count = total_count
        required_count = min(actual_rows, total_count - len(records))

        if len(page_items) != required_count:
            raise ValueError("페이지 길이와 전체 건수가 일치하지 않습니다.")

        records.extend(page_items)
        print(f"{operation} page {page_no}: {len(records):,}/{total_count:,}건")

        if len(records) == total_count:
            break

        page_no += 1

    return pd.DataFrame(records)
