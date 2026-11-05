import math


PROVIDER_STATUSES = {'OK', 'STARTNODES_NULL', 'ENDNODES_NULL', 'EQUAL_POINTS', 'INVALID_REQUEST', 'NO_RESULTS'}


def nonnegative(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
        raise ValueError(f'경로 {name} 값 오류')
    return value


def select_route(payload):
    status = payload.get('status')
    if status not in PROVIDER_STATUSES or status == 'INVALID_REQUEST':
        raise ValueError('카카오 경로 상태 오류 또는 명세 변경')
    result = dict(provider_status=status, route_count=0, public_transit_minutes_from_seoul=None, total_time_seconds=None, transfer_count=None, reported_walk_seconds=None, distance_m=None, route_type=None, selected_route_index=None)
    if status != 'OK':
        result['collection_status'] = 'provider_no_results' if status == 'NO_RESULTS' else status.lower()
        return result
    routes = payload.get('routes')
    if not isinstance(routes, list) or not routes:
        raise ValueError('OK 응답에 경로가 없습니다.')
    if payload.get('properties', {}).get('total') != len(routes):
        raise ValueError('반환 경로 수 불일치')
    candidates = []
    for index, route in enumerate(routes):
        properties = route['properties']
        duration = nonnegative(properties['totalTime'], 'totalTime')
        transfers = nonnegative(properties['transfers'], 'transfers')
        if properties['type'] not in ['BUS', 'SUBWAY', 'BUS_AND_SUBWAY']:
            raise ValueError('지원하지 않는 새 경로 유형')
        walking = sum(nonnegative(step['properties']['time'], 'walk time') for step in route['steps'] if step['properties']['type'] == 'WALKING')
        distance = nonnegative(properties['totalDistance'], 'totalDistance')
        candidates.append((duration, transfers, walking, index, distance, properties['type']))
    duration, transfers, walking, index, distance, mode = min(candidates)
    result.update(collection_status='ok', route_count=len(routes), public_transit_minutes_from_seoul=round(duration / 60, 4), total_time_seconds=duration, transfer_count=transfers, reported_walk_seconds=walking, distance_m=distance, route_type=mode, selected_route_index=index)
    return result
