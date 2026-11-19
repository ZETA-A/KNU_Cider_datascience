# 철도역 주소·시군구 보완

`data/raw/station_rail_raw.csv`의 349개 역에 `시군구`, `주소`, `지번주소`, `주소출처`, `주소확인일`을 추가했습니다. 원래 네 열의 값과 행 순서를 유지합니다.

| raw 파일 | 내용 |
| --- | --- |
| `station_rail_raw_before_addresses.csv` | 주소 추가 전 원본 |
| `station_addresses.csv` | 역별 주소·시군구 확인표와 출처 |
| `official_station_addresses_20250711.csv` | 국가철도공단 공식 주소 원본, CP949 |
| `address_responses/` | 역별 온라인 장소 검색 응답과 검색일 |
| `station_address_sources.json` | 출처·확인 방법·수집 요약 |

국가철도공단 주소와 온라인 지도 검색을 대조했습니다. 환승역, 동명이역, 이전역과 화물역은 별도로 검토했습니다. 장락역은 폐역의 옛 주소를 웹자료로 확인했습니다. 각각의 확인 출처는 `station_addresses.csv`에 기록했습니다.

```sh
python3 preprocessing/rail/src/add_station_addresses.py
python3 preprocessing/rail/src/process_rail.py
```

주소 확인표에 없는 역은 오류로 표시합니다. 전처리 결과는 `data/processed/station_classification.csv`에 저장합니다. 시군구 코드는 공통 지역코드 모듈의 2025-12-31 기준표에 연결합니다.
`region_code`는 일반구를 상위 시로 합산한 분석 단위의 5자리 코드이고, `province`·`region`은 해당 코드의 시도·지역명입니다. `시군구`와 주소는 실제 확인한 표기를 보존합니다. `region_reference_date`에 코드 기준일, `region_mapping_method`에 연결 방법을 기록합니다.

2026년 분구된 영종구는 2025년 중구, 서해구는 2025년 서구로 연결합니다. 화성시의 신설 일반구는 화성시로 합산합니다. 이름이 확인되지 않는 지역은 오류로 표시합니다.
[인천광역시 행정체제 개편 안내](https://www.incheon.go.kr/IC01070101)
[인천연구원 행정구역 개편 자료](https://www.ii.re.kr/storage/report/BB0000051725.pdf)
 일반구는 `성남시 분당구`처럼 주소의 시·구를 함께 보존합니다. `지역`은 기존 TAGO 시도명이고 `주소시도`는 검색 주소에 표시된 시도명입니다.

원본에는 폐역과 화물역이 포함됩니다. `지도역명`과 `역분류`는 검색 시점의 지도 표기를 보존하며, 실제 여객 정차 여부와 별도로 확인해야 합니다. 도로명주소가 없는 경우 지번주소를 사용합니다.

[국가철도공단 철도역 정보](https://www.data.go.kr/data/15067652/fileData.do)
