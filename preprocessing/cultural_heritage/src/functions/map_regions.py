import re
from collections import defaultdict

import pandas as pd


def map_regions(records, crosswalk_file, legal_file):
    from preprocessing.region_code.src.region_lookup import find_region, load_region_lookup, PROVINCE_ALIASES
    lookup = load_region_lookup(crosswalk_file)

    def province_of(province, region):
        province = province.strip()
        if province in ['전남광주', '전남광주통합특별시', '전남광주특별시']:
            province = '광주광역시' if region in ['동구', '서구', '남구', '북구', '광산구'] else '전라남도'
        return PROVINCE_ALIASES.get(province, province)

    legal = pd.read_csv(legal_file, sep='\t', encoding='cp949', dtype=str)
    token_index = defaultdict(dict)
    parent_index = defaultdict(set)
    for name in legal['법정동명']:
        parts = name.split()
        if len(parts) < 3:
            continue
        province = province_of(parts[0], parts[1])
        match = find_region(province, parts[1], lookup)
        if not match:
            continue
        tokens = parts[1:] if province == '세종특별자치시' else parts[2:]
        for token in tokens:
            token_index[province].setdefault(token, {})[match['region_code']] = match
    for name in legal.loc[legal['폐지여부'].eq('존재'), '법정동명']:
        parts = name.split()
        if len(parts) != 3:
            continue
        province = province_of(parts[0], parts[1])
        candidates = token_index[province].get(parts[2], {})
        if len(candidates) == 1:
            parent_index[(province, parts[1])].update(candidates)
    code_lookup = {value[0]: dict(region_code=value[0], province=key[0], region=value[1]) for key, value in lookup.items()}
    canonical_regions = {(entry['province'], entry['region_code']): entry for entries in token_index.values() for candidates in entries.values() for entry in candidates.values()}
    rows = []
    for row in records.itertuples(index=False):
        province = province_of(row.ccbaCtcdNm, row.ccsiName)
        region = re.sub(r'\s+', ' ', row.ccsiName.strip())
        match = find_region(province, region, lookup)
        method = 'region_name' if match else 'unmatched'
        if not match and hasattr(row, 'list_province'):
            catalog_province = province_of(row.list_province, row.list_region)
            match = find_region(catalog_province, row.list_region, lookup)
            if match:
                method = 'catalog_region'
                province = catalog_province
        address = re.sub(r'\s+', ' ', row.ccbaLcad.strip())
        if not match:
            parts = address.split()
            if len(parts) >= 2:
                address_province = province_of(parts[0], parts[1])
                address_match = find_region(address_province, parts[1], lookup)
                if address_match:
                    match, method = address_match, 'address_region'
        if not match and address:
            address_text = re.sub(r'(경기|경북|충남|전남|경남|강원)전역', ' ', address)
            named = {entry['region_code']: entry for entry in canonical_regions.values() if re.search(r'(?<![가-힣])' + re.escape(entry['region']) + r'(?![가-힣])', address_text)}
            if len(named) == 1:
                match, method = next(iter(named.values())), 'unique_address_region'
        if not match:
            targets = parent_index.get((province, region), set())
            if len(targets) == 1:
                match, method = code_lookup[next(iter(targets))], 'legal_locality_crosswalk'
        if not match and address:
            words = set(re.findall(r'[가-힣0-9]+', address))
            scores, candidates = defaultdict(int), {}
            for word in words:
                for code, candidate in token_index.get(province, {}).get(word, {}).items():
                    targets = parent_index.get((province, region), set())
                    if targets and code not in targets:
                        continue
                    scores[code] += 1
                    candidates[code] = candidate
            if scores:
                best = max(scores.values())
                codes = [code for code, score in scores.items() if score == best]
                if len(codes) == 1:
                    match, method = candidates[codes[0]], 'legal_address_locality'
                else:
                    method = 'ambiguous_address'
        rows.append(dict(heritage_id=row.heritage_id, region_code=match['region_code'] if match else None, province=match['province'] if match else province, region=match['region'] if match else None, region_mapping=method))
    mapped = pd.DataFrame(rows)
    return records.merge(mapped, on='heritage_id', validate='one_to_one')
