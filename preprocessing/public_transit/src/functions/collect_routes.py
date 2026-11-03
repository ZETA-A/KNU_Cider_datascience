import hashlib
import json

import pandas as pd

from functions.select_route import select_route


def collect_routes(client, origin, halls, raw_dir):
    rows, files = [], []
    for hall in halls.itertuples():
        row = dict(region_code=hall.region_code, province=hall.province, region=hall.region, origin_name=origin['place_name'], hall_name=hall.hall_name, latitude=hall.latitude, longitude=hall.longitude, coordinate_status=hall.coordinate_status, coordinate_source=hall.source, coordinate_collected_at=hall.coordinate_collected_at, provider='Kakao', direction='seoul_to_region', historical_year=None)
        if hall.coordinate_status != 'matched':
            row.update(collection_status='coordinate_' + hall.coordinate_status, provider_status=None)
        else:
            params = dict(start_x=origin['x'], start_y=origin['y'], end_x=str(hall.longitude), end_y=str(hall.latitude), s_name=origin['place_name'], e_name=hall.hall_name, input_coord='WGS84', output_coord='WGS84')
            saved = client.fetch('routes', hall.region_code, params)
            row.update(select_route(saved['response']), collected_at=saved['collected_at'])
            path = raw_dir / 'routes' / f'{hall.region_code}.json'
            files.append(dict(path=str(path.relative_to(raw_dir)), sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
        rows.append(row)
        print(f'[ROUTE] {hall.region_code} {hall.region}: {row["collection_status"]}')
    (raw_dir / 'collection_complete.json').write_text(json.dumps(dict(origin=origin, regions=len(halls), files=files, selection_rule='totalTime, transfers, reported WALKING step time, response index'),ensure_ascii=False,indent=2),encoding='utf-8')
    return pd.DataFrame(rows)
