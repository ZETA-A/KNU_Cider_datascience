import re
from pathlib import Path

import openpyxl
import pandas as pd

FACILITY_TYPES = {
    '국립도서관': ('national_library_count', '도서관명'),
    '공공도서관': ('public_library_count', '도서관명'),
    '박물관': ('museum_count', '박물관명'),
    '미술관': ('art_museum_count', '미술관명'),
    '생활문화센터': ('community_culture_center_count', '생활문화센터명'),
    '문예회관': ('arts_center_count', '시설명'),
    '지방문화원': ('local_culture_center_count', '문화원명'),
    '문화의집': ('culture_house_count', '문화의집'),
    '문학관': ('literature_museum_count', '문학관명'),
}


def normalize(value) -> str:
    return re.sub(r'\s+', '', str(value or ''))


def load_facilities(raw_dir: Path, years: tuple[int, ...]) -> pd.DataFrame:
    records = []
    for year in years:
        path = raw_dir / f'dataset_{year}.xlsx'
        workbook = openpyxl.load_workbook(path, read_only=True, data_only=True)
        try:
            for facility_type, (count_column, name_header) in FACILITY_TYPES.items():
                if facility_type not in workbook.sheetnames:
                    raise ValueError(f'{path.name}: {facility_type} 시트 누락')
                sheet = workbook[facility_type]
                rows = list(sheet.values)
                expected_date = f"('{str(year)[2:]}.1.1.기준)"
                if not any(normalize(value) == expected_date for row in rows[:4] for value in row):
                    raise ValueError(f'{path.name} {facility_type}: 기준일 변경')
                headers = [(i, [normalize(value) for value in row]) for i, row in enumerate(rows[:8])]
                header_row, header = next((i, row) for i, row in headers if name_header in row)
                name_index = header.index(name_header)
                address_index = next(i for i, value in enumerate(header) if value in ['주소', '박물관주소', '미술관주소', '문학관주소'])
                district_index = next(i for _, row in headers for i, value in enumerate(row) if value == '시군구')
                province_index = next((i for _, row in headers for i, value in enumerate(row) if value in ['시도', '시·도', '광역시·도']), None)
                count = 0
                for row_number, row in enumerate(rows, start=1):
                    serial = row[0]
                    if row_number <= header_row + 1 or not str(serial).strip().isdigit():
                        continue
                    if not row[name_index]:
                        if facility_type != '생활문화센터' or year != 2023 or row_number not in [64, 71]:
                            raise ValueError(f'{path.name} {facility_type} {row_number}행: 시설명 누락')
                    if not row[district_index] and not (province_index is not None and row[province_index]):
                        raise ValueError(f'{path.name} {facility_type} {row_number}행: 시설의 지역 누락')
                    records.append(dict(
                        year=year, reference_date=f'{year}0101', facility_type=facility_type,
                        count_column=count_column, source_row=row_number,
                        source_province=row[province_index] if province_index is not None else '',
                        source_region=row[district_index], name=str(row[name_index] or f'미기재_연번{serial}').strip(),
                        address=str(row[address_index] or '').strip(),
                    ))
                    count += 1
                if not count:
                    raise ValueError(f'{path.name}: {facility_type} 시설 없음')
                print(f'[LOAD] {year} {facility_type}: {count}행')
        finally:
            workbook.close()
    return pd.DataFrame(records)
