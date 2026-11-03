import json

import pandas as pd

from functions.classify_records import CULTURAL_GROUPS


def annual_membership(records, year):
    cutoff = pd.Timestamp(year, 12, 31)
    starts_before = records.designation_max.le(cutoff)
    ends_after = records.cancellation_min.gt(cutoff)
    current = records.ccbaCncl.eq('N') & records.ccbaCndt.eq('')
    inconsistent = records.date_status.eq('inconsistent_dates')
    active = starts_before & (current | (records.ccbaCncl.eq('Y') & ends_after)) & ~inconsistent
    definitely_out = records.designation_min.gt(cutoff) | (records.ccbaCncl.eq('Y') & records.cancellation_max.le(cutoff))
    uncertain = (~active & ~definitely_out) | inconsistent
    return active, uncertain


def aggregate_heritage(records, reference, years, raw_dir, collection_date):
    cultural = records[records.in_scope & records.count_excluded_reason.eq('')].copy()
    pending = records[records.group.eq('unclassified_monument')].copy()
    linked = cultural[cultural.region_code.notna()]
    outputs = []
    unmapped_relevant_ids = set()
    unmapped_by_year = {}
    for year in years:
        active, uncertain = annual_membership(linked, year)
        year_result = reference[['region_code', 'province', 'region']].copy()
        year_result.insert(0, 'year', year)
        counts = linked[active].groupby('region_code').heritage_id.nunique()
        year_result['known_active_designations'] = year_result.region_code.map(counts).fillna(0).astype('Int64')
        unknown_counts = linked[uncertain].groupby('region_code').heritage_id.nunique()
        year_result['unknown_date_records'] = year_result.region_code.map(unknown_counts).fillna(0).astype(int)
        for group in CULTURAL_GROUPS:
            values = linked[active & linked.group.eq(group)].groupby('region_code').heritage_id.nunique()
            column = group + '_count_estimate'
            year_result[column] = year_result.region_code.map(values).fillna(0).astype('Int64')
            affected = set(linked.loc[uncertain & linked.group.eq(group), 'region_code'])
            year_result.loc[year_result.region_code.isin(affected), column] = pd.NA
        year_result['cultural_heritage_count_estimate'] = year_result.known_active_designations.copy()
        year_result.loc[year_result.unknown_date_records.gt(0), 'cultural_heritage_count_estimate'] = pd.NA
        scope_active, scope_uncertain = annual_membership(pending, year)
        scope_pending = pending[scope_active | scope_uncertain]
        scope_counts = scope_pending.groupby('region_code').heritage_id.nunique()
        year_result['unknown_classification_records'] = year_result.region_code.map(scope_counts).fillna(0).astype(int)
        classification_affected = year_result.unknown_classification_records.gt(0)
        year_result.loc[classification_affected, ['cultural_heritage_count_estimate', 'provincial_designated_count_estimate']] = pd.NA
        all_active, all_uncertain = annual_membership(cultural, year)
        missing = pd.concat([cultural[(all_active | all_uncertain) & cultural.region_code.isna()], scope_pending[scope_pending.region_code.isna()]])
        unmapped_relevant_ids.update(missing.heritage_id)
        unmapped_by_year[year] = int(missing.heritage_id.nunique())
        by_province = missing.groupby('province').heritage_id.nunique()
        year_result['unmapped_records_in_province'] = year_result.province.map(by_province).fillna(0).astype(int)
        year_result['estimate_status'] = 'reconstructed_from_current_records'
        year_result.loc[year_result.unmapped_records_in_province.gt(0), 'estimate_status'] = 'incomplete_region_mapping'
        year_result.loc[year_result.unknown_date_records.gt(0), 'estimate_status'] = 'unknown_designation_interval'
        year_result.loc[classification_affected, 'estimate_status'] = 'unknown_heritage_classification'
        year_result['collection_date'] = collection_date
        year_result['is_estimate'] = True
        outputs.append(year_result)
    result = pd.concat(outputs, ignore_index=True)
    if result.duplicated(['year', 'region_code']).any():
        raise ValueError('연도·지역 코드 중복')
    records[~records.in_scope].to_csv(raw_dir / 'excluded_or_unclassified.csv', index=False, encoding='utf-8-sig')
    cultural[cultural.region_code.isna()].to_csv(raw_dir / 'unmapped_heritage.csv', index=False, encoding='utf-8-sig')
    pending.to_csv(raw_dir / 'unknown_classification.csv', index=False, encoding='utf-8-sig')
    cultural[cultural.date_status.ne('ok')].to_csv(raw_dir / 'unknown_dates.csv', index=False, encoding='utf-8-sig')
    linked[['heritage_id', 'ccbaMnm1', 'ccbaAsdt', 'ccbaCncl', 'ccbaCndt', 'province', 'region', 'region_code', 'region_mapping', 'region_source_url', 'region_source_evidence', 'group', 'date_status']].to_csv(raw_dir / 'linked_heritage.csv', index=False, encoding='utf-8-sig')
    report = dict(source_records=len(records), excluded_duplicate_parent_records=int(records.count_excluded_reason.ne('').sum()), reviewed_region_records=int(records.region_mapping.eq('reviewed_web_source').sum()), unmapped_relevant_records=len(unmapped_relevant_ids), unmapped_active_or_uncertain_by_year=unmapped_by_year, cultural_records=len(cultural), natural_records=int(records.group.eq('natural').sum()), intangible_records=int(records.group.eq('intangible').sum()), unclassified_or_legacy_records=int(records.group.isin(['unclassified', 'legacy_mixed', 'unclassified_monument']).sum()), linked_cultural_records=len(linked), unmapped_cultural_records=int(cultural.region_code.isna().sum()), cultural_records_with_unknown_dates=int(cultural.date_status.str.startswith('unknown').sum()), cultural_records_with_inconsistent_dates=int(cultural.date_status.eq('inconsistent_dates').sum()), cultural_records_with_partial_dates=int(cultural.date_status.eq('partial_date').sum()), uncertain_classification_records=len(pending), annual_rows=len(result), region_count=len(reference), status_counts=result.estimate_status.value_counts().to_dict(), annual_known_active=result.groupby('year').known_active_designations.sum().astype(int).to_dict())
    (raw_dir / 'validation.json').write_text(json.dumps(report, ensure_ascii=False, indent=2))
    return result, report
