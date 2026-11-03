import re
import unicodedata

import pandas as pd
from openpyxl import load_workbook

from functions.industry_categories import COUNT_COLUMNS, INDUSTRY_COLUMNS
from functions.validate_counts import validate_counts


def load_business(raw_dir, years):
    records = []
    for year in years:
        files = sorted((raw_dir / str(year)).glob('*.xlsx'))
        if len(files) != 17:
            raise ValueError(f'{year}: 광역단체 파일이 17개여야 합니다. 현재 {len(files)}개')
        for path in files:
            province = unicodedata.normalize('NFC', path.stem)
            workbook = load_workbook(path, read_only=True, data_only=True)
            try:
                if len(workbook.worksheets) != 1:
                    raise ValueError(f'{path.name}: 시트 구조 확인 필요')
                rows = workbook.worksheets[0].iter_rows(max_col=4, values_only=True)
                headers = [next(rows) for _ in range(4)]
                if tuple(headers[3][:4]) != ('AD_CD_INDST_IDV_CD', 'CPNM1', 'INDST_NM', 'C1'):
                    raise ValueError(f'{path.name}: 원본 열 구조 불일치')
                totals = []
                categories = {}
                for row in rows:
                    code, region, industry, count = row[:4]
                    code = str(code).strip()
                    category = re.fullmatch(r'(\d{2}|\d{5})([A-S])', code)
                    if industry != '전산업' and not category:
                        continue
                    if industry == '전산업' and (not code.isdigit() or len(code) not in (3, 6)):
                        raise ValueError(f'{path.name}: 지역·산업 코드 확인 필요 {code}')
                    if category and count in (None, '', 'X', 'x', '-'):
                        count = pd.NA
                    elif isinstance(count, bool) or not isinstance(count, (int, float)) or count < 0 or int(count) != count:
                        raise ValueError(f'{path.name}: {region} {industry} 사업체수 결측·비공개·형식 오류')
                    if category:
                        prefix, letter = category.groups()
                        group = categories.setdefault(prefix, {})
                        if letter in group:
                            raise ValueError(f'{path.name}: {code} 대분류 중복')
                        group[letter] = (str(region).strip(), int(count) if pd.notna(count) else pd.NA)
                    else:
                        totals.append(dict(year=year, source_province=province,
                                           source_region=str(region).strip(), source_code=code,
                                           business_establishment_count=int(count)))
                if set(categories) != {row['source_code'][:-1] for row in totals}:
                    raise ValueError(f'{path.name}: 전산업·대분류 지역 범위 불일치')
                for row in totals:
                    group = categories[row['source_code'][:-1]]
                    if set(group) != set(INDUSTRY_COLUMNS):
                        raise ValueError(f"{path.name}: {row['source_region']} 대분류 누락")
                    if any(name != row['source_region'] for name, _ in group.values()):
                        raise ValueError(f'{path.name}: 전산업·대분류 지역명 불일치')
                    row.update({column: group[letter][1] for letter, column in INDUSTRY_COLUMNS.items()})
                    validate_counts([row[column] for column in INDUSTRY_COLUMNS.values()],
                                    row['business_establishment_count'], f"{path.name} {row['source_region']} 대분류")
            finally:
                workbook.close()
            province_rows = [row for row in totals if len(row['source_code']) == 3]
            if len(province_rows) != 1:
                raise ValueError(f'{path.name}: 광역단체 전산업 합계 확인 필요')
            province_total = province_rows[0]
            local_rows = [row for row in totals if len(row['source_code']) == 6]
            if not local_rows or any(not row['source_code'].startswith(province_total['source_code'][:2]) for row in local_rows):
                raise ValueError(f'{path.name}: 시군구 코드 범위 불일치')
            for row in local_rows:
                for column in COUNT_COLUMNS:
                    row[f'province_{column}'] = province_total[column]
            records.extend(local_rows)
            print(f'[LOAD] {year} {province}: 지역 합계 {len(local_rows)}행', flush=True)
    result = pd.DataFrame(records)
    if result.duplicated(['year', 'source_code']).any():
        raise ValueError('원본 연도·지역 코드 중복')
    return result
