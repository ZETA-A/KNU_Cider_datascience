import re

import pandas as pd
from functions.fetch_places import fetch_places

REFINED_QUERIES = {'정안': '정안 고속버스 환승', '호남제일': '호남제일문 고속버스', '서충주': '서충주 고속버스 정류장', '대전도룡': '도룡 고속버스 정류장', '인삼랜드': '인삼랜드 고속버스 환승'}

QUERY_ALIASES = {
    '부산': '부산종합버스터미널', '부산서부': '부산서부버스터미널',
    '광주(유·스퀘어)': '유스퀘어 광주종합버스터미널',
}


def clean(value):
    return re.sub(r'[^가-힣a-zA-Z0-9]', '', value)


def load_kakao_key(path):
    for line in path.read_text().splitlines():
        if '=' in line and line.split('=', 1)[0].strip() == 'KAKAO_REST_API_KEY':
            return line.split('=', 1)[1].strip().strip('"').strip("'")
    raise ValueError('터미널 주소 확인용 KAKAO_REST_API_KEY 누락')


def link_terminals(schedules, raw_dir, crosswalk_file, kakao_env):
    from preprocessing.region_code.src.region_lookup import find_region, load_region_lookup, PROVINCE_ALIASES
    lookup = load_region_lookup(crosswalk_file)
    key = load_kakao_key(kakao_env)
    region_file = crosswalk_file.with_name('region_codes.csv')
    reference = pd.read_csv(region_file, dtype=str)
    cache_dir = raw_dir / 'terminal_places'
    cache_dir.mkdir(parents=True, exist_ok=True)
    terminals = schedules[['service', 'dep_terminal_id', 'dep_terminal_name', 'dep_province_hint']].drop_duplicates()
    rows = []
    for terminal in terminals.itertuples(index=False):
        name = terminal.dep_terminal_name
        hint = PROVINCE_ALIASES.get(terminal.dep_province_hint, terminal.dep_province_hint)
        hint = {'세종특별시': '세종특별자치시'}.get(hint, hint)
        prefix_matches = reference[reference.apply(lambda r: (not hint or r.province == hint) and len(r.region.rstrip('시군구')) >= 2 and clean(name).startswith('세종' if r.region == '세종특별자치시' else clean(r.region.rstrip('시군구'))), axis=1)]
        if len(prefix_matches) == 1:
            match = prefix_matches.iloc[0]
            rows.append({**terminal._asdict(), 'region_code': match.region_code, 'province': match.province, 'region': match.region, 'place_id': None, 'place_name': None, 'address': None, 'mapping_status': 'name_prefix'})
            continue
        query = QUERY_ALIASES.get(name, f'{hint} {name} 버스터미널'.strip())
        path = cache_dir / f'{terminal.service}_{terminal.dep_terminal_id}.json'
        saved = fetch_places(query, path, key)

        def matched_candidates(saved):
            candidates = {}
            scores = {}
            for place in saved['response']['documents']:
                if not any(word in place.get('category_name', '') for word in ['버스터미널', '버스정류장']):
                    continue
                tokens = (place.get('address_name') or '').split()
                if len(tokens) < 2:
                    continue
                province, region = tokens[:2]
                if province in ['전남광주통합특별시', '전남광주']:
                    province = '광주광역시' if region in ['동구', '서구', '남구', '북구', '광산구'] else '전라남도'
                if province in ['인천', '인천광역시'] and region == '서해구':
                    region = '서구'
                linked = find_region(province, region, lookup)
                if not linked or (hint and hint != linked['province'] and not (hint == '경상북도' and linked['province'] == '대구광역시')):
                    continue
                needle = clean(re.sub(r'\(.*?\)', '', name))
                location_name = needle
                for metro in ['서울', '부산', '대구', '대전', '인천', '광주', '울산']:
                    if needle.startswith(metro) and len(needle) > len(metro):
                        if not hint and not linked['province'].startswith(metro):
                            location_name = None
                        else:
                            location_name = needle[len(metro):]
                        break
                if location_name is None:
                    continue
                if name not in QUERY_ALIASES and location_name not in clean(place['place_name'] + place['address_name']):
                    continue
                candidates[place['id']] = (place, linked)
                scores[place['id']] = 3 if needle in clean(place['place_name']) else (2 if location_name in clean(place['place_name']) else 1)
            if scores:
                best = max(scores.values())
                candidates = {identifier: candidate for identifier, candidate in candidates.items() if scores[identifier] == best}
            return candidates

        candidates = matched_candidates(saved)
        if not candidates:
            stop_query = f'{hint} {name} 정류장'.strip()
            stop_path = path.with_name(path.stem + '_stops.json')
            stop_saved = fetch_places(stop_query, stop_path, key)
            candidates = matched_candidates(stop_saved)
        if not candidates and name in REFINED_QUERIES:
            refined = fetch_places(REFINED_QUERIES[name], path.with_name(path.stem + '_refined.json'), key)
            candidates = matched_candidates(refined)
        row = terminal._asdict()
        row.update(region_code=None, province=None, region=None, place_id=None, place_name=None, address=None, mapping_status='not_found')
        if len(candidates) == 1:
            place, linked = next(iter(candidates.values()))
            row.update(**linked, place_id=place['id'], place_name=place['place_name'], address=place['address_name'], mapping_status='matched')
        elif candidates:
            codes = {linked['region_code'] for _, linked in candidates.values()}
            if len(codes) == 1:
                row.update(**next(iter(candidates.values()))[1], mapping_status='region_only')
            else:
                row['mapping_status'] = 'ambiguous'
        rows.append(row)
    return pd.DataFrame(rows)
