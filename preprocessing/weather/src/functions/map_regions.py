import pandas as pd

from functions.geo import distance_km


def map_regions(stations, quality, reference, points, max_distance_km):
    if max_distance_km <= 0:
        raise ValueError('외부 관측소 허용 거리는 양수여야 합니다.')
    coverage = quality.groupby('station_id').agg(
        total_valid=('temperature_valid_days', 'sum'),
        total_rain_valid=('precipitation_valid_days', 'sum'),
        minimum_observed=('observed_days', 'min'),
        complete_years=('complete_year', 'sum'),
    )
    candidates = stations.loc[stations.eligible_region_history & stations.region_code.ne('')].merge(coverage, left_on='station_id', right_index=True, validate='one_to_one')
    candidates = candidates[candidates.minimum_observed.gt(0)].copy()
    candidates['coverage_score'] = candidates.total_valid + candidates.total_rain_valid
    external_pool = candidates[candidates.complete_years.eq(quality.year.nunique())]
    rows = []
    for region in reference.itertuples():
        point = points.loc[points.region_code.eq(region.region_code)].iloc[0]
        local_all = candidates[candidates.region_code.eq(region.region_code)].copy()
        local = local_all[local_all.complete_years.eq(quality.year.nunique())]
        pool = local if not local.empty else external_pool.copy()
        pool = pool.copy()
        pool['distance_km'] = [distance_km(point.latitude, point.longitude, r.latitude, r.longitude) for r in pool.itertuples()]
        external = local.empty
        if external:
            pool = pool[pool.distance_km.le(max_distance_km)]
            pool = pool.sort_values(['distance_km', 'coverage_score', 'station_id'], ascending=[True, False, True])
        else:
            pool = pool.sort_values(['coverage_score', 'distance_km', 'station_id'], ascending=[False, True, True])
        if pool.empty and not local_all.empty:
            pool = local_all.copy()
            pool['distance_km'] = [distance_km(point.latitude, point.longitude, r.latitude, r.longitude) for r in pool.itertuples()]
            pool = pool.sort_values(['coverage_score', 'distance_km', 'station_id'], ascending=[False, True, True])
            external = False
        row = dict(region_code=region.region_code, province=region.province, region=region.region, region_latitude=point.latitude, region_longitude=point.longitude, coordinate_method=point.point_method, mapping_method='no_station_within_limit', station_id=None, station_name=None, distance_km=None, external_station=None, station_elevation_m=None, station_location_changed=None, elevation_checked=False, local_station_count=len(local_all))
        if not pool.empty:
            selected = pool.iloc[0]
            row.update(station_id=selected.station_id, station_name=selected.station_name, station_region_code=selected.region_code, distance_km=round(selected.distance_km, 3), external_station=external, station_elevation_m=selected.elevation_m, station_location_changed=selected.location_changed, mapping_method='nearest_external_proxy' if external else 'within_region_coverage')
        rows.append(row)
    return pd.DataFrame(rows)
