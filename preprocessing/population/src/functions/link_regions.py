import re
from pathlib import Path

import pandas as pd

from preprocessing.region_code.src.region_lookup import find_region, load_region_lookup


def link_regions(df: pd.DataFrame, code_dir: Path) -> pd.DataFrame:
    lookup = load_region_lookup(code_dir / 'processed' / 'region_crosswalk.csv')
    dates = pd.read_csv(code_dir / 'raw' / 'region_code_dates.csv', dtype=str, keep_default_na=False)
    official_names = dates.set_index('legal_code')['name'].to_dict()
    rows = []
    excluded = 0
    for row in df.itertuples(index=False):
        match = re.fullmatch(r'\s*(.*?)\s*(?:\(([0-9]{10})\))?\s*', row.행정구역)
        if not match:
            raise ValueError(f'행정구역 형식 오류: {row.행정구역}')
        name, source_code = match.groups()
        parts = name.split()
        if source_code and source_code[2:] == '00000000':
            excluded += 1
            continue
        if source_code and official_names.get(source_code) != ' '.join(parts):
            raise ValueError(f'원본 코드와 공식 지역명 불일치: {row.행정구역}')
        province = parts[0]
        district = ' '.join(parts[1:]) if len(parts) > 1 else province
        region = find_region(province, district, lookup)
        if not region:
            raise ValueError(f'공통 코드 미연결: {row.행정구역}')
        rows.append(dict(
            year=row.year, source_code=source_code, source_region=district,
            **region, population=row.population,
        ))
    print(f'[CHECK] 시도 합계 {excluded}행 제외, 지역 코드 연결 완료')
    return pd.DataFrame(rows)
