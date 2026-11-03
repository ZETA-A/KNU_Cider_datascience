import pandas as pd

from preprocessing.region_code.src.region_lookup import find_region, load_region_lookup


def link_regions(records, crosswalk_file):
    lookup = load_region_lookup(crosswalk_file)
    rows = []
    for _, group in records.groupby(['year', 'source_province'], sort=False):
        cities = {row.source_code[:4]: row.source_region for row in group.itertuples()
                  if row.source_region.endswith('시')}
        for row in group.to_dict('records'):
            region = row['source_region']
            parent = cities.get(row['source_code'][:4]) if region.endswith('구') else None
            source_name = f'{parent} {region}' if parent else region
            match = find_region(row['source_province'], source_name, lookup)
            if not match:
                raise ValueError(f"지역 코드 미연결: {row['year']} {row['source_province']} {source_name}")
            row.update(match)
            row['is_general_district'] = bool(parent)
            rows.append(row)
    return pd.DataFrame(rows)
