import warnings
from pathlib import Path

import openpyxl
import pandas as pd


def text(value):
    return "" if value is None else str(value).strip()


def load_data(raw_data_dir: Path, start_year: int, end_year: int) -> pd.DataFrame:
    records = []
    for year in range(start_year, end_year + 1):
        path = raw_data_dir / f"festivals_{year}.xlsx"
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", message="Data Validation extension is not supported.*")
            workbook = openpyxl.load_workbook(path, read_only=True, data_only=True)
        try:
            sheet_name = "조사표" if year == 2025 else "세부현황"
            sheet = workbook[sheet_name]
            with warnings.catch_warnings():
                warnings.filterwarnings("ignore", message="Data Validation extension is not supported.*")
                rows = list(sheet.values)
            header = rows[4] if year >= 2024 else rows[5]
            if text(header[1]) != "연번" or text(header[4]) != "축제명":
                raise ValueError(f"{path.name}의 열 구성이 변경되었습니다.")
            if year == 2025 and tuple(map(text, rows[6][8:11])) != ("시도", "시군구", "읍면동"):
                raise ValueError("2025년 개최장소 지역 열이 변경되었습니다.")
            count = 0
            for row_number, row in enumerate(rows, 1):
                if not isinstance(row[1], (int, float)) or not row[4]:
                    continue
                period = text(row[6]) if year != 2025 else "|".join(map(text, row[11:17]))
                records.append({
                    "year": year, "source_file": path.name,
                    "source_sheet": sheet_name, "source_row": row_number,
                    "source_province": text(row[2]), "source_region": text(row[3]),
                    "festival_name": text(row[4]),
                    "venue": text(row[6] if year == 2025 else row[7]),
                    "period_text": period,
                    "venue_province": text(row[8]) if year == 2025 else "",
                    "venue_region": text(row[9]) if year == 2025 else "",
                })
                count += 1
            expected = workbook["총괄"]["S6"].value
            if count != expected:
                raise ValueError(f"{year}년 원본 총괄 {expected}건과 상세 {count}건이 다릅니다.")
            print(f"[LOAD] {path.name}: {count:,}건")
        finally:
            workbook.close()
    return pd.DataFrame(records)
