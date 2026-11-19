# 서울행 버스 운행횟수

TAGO 고속·시외버스 API에서 기준일의 서울행 예정 배차표를 수집하고 시군구별로 집계합니다. 실제 운행 실적이나 2023~2025년 당시 값은 아닙니다.

## 실행

```bash
pip install -r preprocessing/seoul_bound_buses/requirements.txt
python preprocessing/seoul_bound_buses/src/collect_seoul_bound_buses.py
python preprocessing/seoul_bound_buses/src/preprocess_seoul_bound_buses.py
```

`preprocessing/.env`에 `TAGO_SERVICE_KEY`의 Decoding 값을 설정하고 두 서비스 모두 활용승인을 받습니다. 서비스별 키가 다르면 `TAGO_EXPRESS_BUS_SERVICE_KEY`, `TAGO_INTERCITY_BUS_SERVICE_KEY`를 사용합니다.

수집 기준일은 실행 당일입니다. 전처리 파일의 `REFERENCE_DATE`도 같은 날짜로 맞춥니다. 주소 보완에는 공통 `preprocessing/.env`의 `KAKAO_REST_API_KEY`를 사용하며 `KAKAO_ENV`로 경로를 변경할 수 있습니다.

## 입력·출력

- 지역 기준: `../region_code/data/processed/region_codes.csv`, `region_crosswalk.csv`
- 원본: `data/raw/기준일/`의 코드표·전체 페이지 응답·배차표·구간별 조회 상태
- 검증: 같은 raw 폴더의 `terminal_regions.csv`, `unmapped_schedules.csv`, `duplicate_candidates.csv`, `validation.json`
- 결과: `data/processed/seoul_bound_buses.csv` 한 파일

결과 열은 기준일·지역 코드·광역단체·지역명, `express_bus_count`, `intercity_bus_count`, `seoul_bound_bus_count`, `collection_status`입니다.

## 처리 기준

- 지방 → 서울 방향이며 환승 경로·시내/광역버스는 제외합니다. 공항·도심공항 출도착지도 제외합니다.
- 고속버스 서울경부·센트럴시티·동서울·상봉·남부와 시외버스 코드표의 서울 소재 일반 목적지를 조회합니다. 동일 이름의 ID도 생략하지 않습니다.
- 지역명이 명확한 터미널은 공통 코드표의 유일한 이름 접두어로 연결합니다(`name_prefix`). 나머지는 카카오 터미널·정류장 주소로 연결하며, 주소 후보들이 같은 지역이면 `region_only`로 표시합니다. 미확정 배차는 별도 보존합니다. 일반구는 공통 코드표에 따라 상위 시로 합칩니다.
- 실제 응답의 12자리·14자리 시각을 통일하고 24시 표기는 익일 시각으로 변환합니다. 집계일은 원본의 운행일 기준이며, 도착이 출발보다 이른 표기는 `timestamp_anomalies.csv`에 남깁니다.
- 동일 서비스·터미널 ID·노선·출발/도착시각·등급의 반복 행을 제거합니다. 물리적 터미널 또는 동일 지역·명칭, 도착지, 출발/도착시각, 등급이 같은 표기는 중복 후보로 묶습니다. 총수는 서비스 간 중복 후보도 제외하므로 서비스별 수의 합과 다를 수 있습니다.
- 차량·운행편 고유번호가 없어 한 버스의 여러 정류장 경유와 동시각 별도 차량을 완전히 구분할 수 없습니다. 따라서 결과는 중복 후보를 정리한 배차표 건수이며, 실제 차량 운행횟수로 검증된 값이 아닙니다(`vehicle_count_verified=False`).
- 반환 배차가 없거나 지역 연결이 안 된 경우 횟수는 결측입니다. `no_linked_schedule`은 실제 운행 0회를 뜻하지 않습니다. 서울 출발 지역은 `not_applicable_seoul_origin`입니다.
- 서비스별 하루 9,500회 자체 한도이며, 정상 응답은 캐시로 재사용합니다. 인증·통신·쿼터 오류 또는 수집 도중 날짜가 바뀌면 중단합니다. 전체 수집 완료 전에는 최종 집계를 실행하지 않습니다.
- 기존 CSV는 `archive/`에 보존합니다. 같은 날짜 재실행은 저장된 원본을 재사용합니다.

[고속버스정보](https://www.data.go.kr/data/15098522/openapi.do) · [시외버스정보](https://www.data.go.kr/data/15098541/openapi.do)

## 최초 수집 결과 (2026-11-03)

11,644개 구간에서 원본 4,697건을 확보했습니다. 동일 표기를 정리한 4,670건 중 4,483건이 104개 지역에 연결됐고, 187건은 미연결로 보존했습니다. 나머지 지방 100개 지역은 결측, 서울 25개 구는 집계 대상 밖입니다. 차량 동일성 검토 후보 1,174행이 있어 실제 차량 횟수로 확정할 수 없습니다. 전체 구간 수·원본 해시·기준일·시각 정규화·지역 중복·키 미노출을 검증했습니다.
