import json

import pandas as pd

from functions.normalize_time import normalize_time


DESTINATION_NAMES = {'서울경부': '서울경부', '서울고속버스터미널(경부)': '서울경부'}


def count_schedules(schedules, pairs, mapping, reference, reference_date, raw_dir):
    records = schedules.merge(mapping, on=['service', 'dep_terminal_id', 'dep_terminal_name', 'dep_province_hint'], how='left', validate='many_to_one')
    if records.mapping_status.isna().any():
        raise ValueError('배차-터미널 연결 누락')
    records['departure_at'] = records.depPlandTime.map(normalize_time)
    records['arrival_at'] = records.arrPlandTime.map(normalize_time)
    records['timestamp_status'] = records.arrival_at.ge(records.departure_at).map({True: 'ok', False: 'arrival_before_departure'})
    records[records.timestamp_status.ne('ok')].to_csv(raw_dir / 'timestamp_anomalies.csv', index=False, encoding='utf-8-sig')
    exact_fields = ['service', 'dep_terminal_id', 'arr_terminal_id', 'routeId', 'depPlandTime', 'arrPlandTime', 'gradeNm']
    exact_duplicates = records.duplicated(exact_fields)
    records = records.loc[~exact_duplicates].copy()
    records['destination'] = records.arrPlaceNm.replace(DESTINATION_NAMES)
    records['origin_key'] = records.place_id.where(records.place_id.notna(), records.region_code.fillna(records.dep_province_hint) + ':' + records.dep_terminal_name)
    identity = ['origin_key', 'destination', 'departure_at', 'arrival_at', 'gradeNm']
    records['duplicate_candidate'] = records.duplicated(identity, keep=False)
    records['unresolved_vehicle_identity'] = records.duplicated(['region_code', 'destination', 'departure_at', 'gradeNm'], keep=False)
    schedules_unique = records.drop_duplicates(identity)
    schedules_unique.to_csv(raw_dir / 'deduplicated_schedules.csv', index=False, encoding='utf-8-sig')
    records[records.duplicate_candidate | records.unresolved_vehicle_identity].to_csv(raw_dir / 'duplicate_candidates.csv', index=False, encoding='utf-8-sig')
    records[records.region_code.isna()].to_csv(raw_dir / 'unmapped_schedules.csv', index=False, encoding='utf-8-sig')
    result = reference[['region_code', 'province', 'region']].copy()
    result.insert(0, 'reference_date', reference_date)
    for service, column in [('express', 'express_bus_count'), ('intercity', 'intercity_bus_count')]:
        service_records = records[records.service.eq(service)].drop_duplicates(identity)
        counts = service_records.groupby('region_code').size()
        result[column] = result.region_code.map(counts).astype('Int64')
    total = schedules_unique.groupby('region_code').size()
    result['seoul_bound_bus_count'] = result.region_code.map(total).astype('Int64')
    result['collection_status'] = result.seoul_bound_bus_count.notna().map({True: 'observed_schedules_only', False: 'no_linked_schedule'})
    result.loc[result.province.eq('서울특별시'), 'collection_status'] = 'not_applicable_seoul_origin'
    result['historical_value'] = False
    result['vehicle_count_verified'] = False
    report = dict(reference_date=reference_date, query_pairs=len(pairs), pairs_with_schedules=int(pairs.returned_count.gt(0).sum()), raw_rows=len(schedules), extended_hour_rows=int(records.depPlandTime.str[8:10].eq('24').sum()), timestamp_anomaly_rows=int(records.timestamp_status.ne('ok').sum()), exact_duplicates=int(exact_duplicates.sum()), duplicate_candidate_rows=int(records.duplicate_candidate.sum()), unverified_vehicle_identity_rows=int(records.unresolved_vehicle_identity.sum()), unique_schedule_records=len(schedules_unique), unmapped_schedule_records=int(schedules_unique.region_code.isna().sum()), regions_with_observed_schedules=int(result.seoul_bound_bus_count.notna().sum()), regions_without_linked_schedule=int(result.seoul_bound_bus_count.isna().sum()))
    (raw_dir / 'validation.json').write_text(json.dumps(report, ensure_ascii=False, indent=2))
    return result, report
