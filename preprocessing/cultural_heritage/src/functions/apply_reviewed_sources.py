import pandas as pd


def apply_reviewed_sources(records, reference_dir, crosswalk_file, raw_dir):
    from preprocessing.region_code.src.region_lookup import find_region, load_region_lookup
    lookup = load_region_lookup(crosswalk_file)
    result = records.copy()
    result['region_source_url'] = ''
    result['region_source_evidence'] = ''
    result['count_excluded_reason'] = ''
    overrides = pd.read_csv(reference_dir / 'region_overrides.csv', dtype=str, keep_default_na=False)
    if overrides.heritage_id.duplicated().any():
        raise ValueError('주소 보완표 유산 ID 중복')
    for row in overrides.itertuples(index=False):
        selected = result.heritage_id.eq(row.heritage_id)
        if selected.sum() != 1 or result.loc[selected, 'ccbaMnm1'].iloc[0] != row.heritage_name:
            raise ValueError('주소 보완표와 수집 원본의 유산 ID·명칭 불일치')
        match = find_region(row.province, row.region, lookup)
        if not match:
            raise ValueError('주소 보완표의 지역이 공통 코드표에 없습니다.')
        existing = result.loc[selected, 'region_code'].iloc[0]
        if pd.notna(existing) and existing != match['region_code']:
            raise ValueError('API 주소와 검토한 주소가 다릅니다. 보완 근거를 재검토하세요.')
        for column, value in match.items():
            result.loc[selected, column] = value
        result.loc[selected, 'region_mapping'] = 'reviewed_web_source'
        result.loc[selected, 'region_source_url'] = row.source_url
        result.loc[selected, 'region_source_evidence'] = row.source_reference + '; ' + row.evidence
    parents = pd.read_csv(reference_dir / 'parent_exclusions.csv', dtype=str, keep_default_na=False)
    for row in parents.itertuples(index=False):
        selected = result.heritage_id.eq(row.heritage_id)
        if selected.sum() != 1 or result.loc[selected, 'ccbaMnm1'].iloc[0] != row.heritage_name:
            raise ValueError('상위 묶음 제외표의 ID·명칭 불일치')
        child_ids = row.child_ids.split('|')
        children = result[result.heritage_id.isin(child_ids)]
        if len(children) != len(set(child_ids)) or children.region_code.isna().any() or not children.in_scope.all():
            raise ValueError('상위 묶음의 하위 기록이 누락됐거나 지역 미확정입니다.')
        parent = result.loc[selected].iloc[0]
        for field in ['ccbaAsdt', 'ccbaCncl', 'ccbaCndt']:
            if not children[field].eq(parent[field]).all():
                raise ValueError('상위·하위 기록의 지정·해제 이력이 달라 재검토가 필요합니다.')
        result.loc[selected, 'count_excluded_reason'] = 'bundle_parent_children_already_counted'
        result.loc[selected, 'region_source_url'] = row.source_url
        result.loc[selected, 'region_source_evidence'] = row.evidence
    overrides.to_csv(raw_dir / 'reviewed_region_overrides.csv', index=False, encoding='utf-8-sig')
    result[result.count_excluded_reason.ne('')].to_csv(raw_dir / 'excluded_duplicate_parents.csv', index=False, encoding='utf-8-sig')
    return result
