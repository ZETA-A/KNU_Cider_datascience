# 서울 기준 전국 시군구 자동차 이동시간 전처리

## 1. 개요

서울시청에서 전국 229개 시군구청까지의 자동차 예상 이동시간과 도로거리를 수집한 데이터입니다.

관광객 방문 현황과 교통 접근성의 관계를 분석하기 위해 작성했으며, openrouteservice(ORS)의 자동차 길찾기 API를 활용했습니다.

## 2. 데이터 출처

- 경로 계산 서비스: openrouteservice (ORS)
- 도로망 데이터: OpenStreetMap (OSM)
- 경로 탐색 방식: `driving-car`
- 출발지: 서울시청 (경도 126.9784, 위도 37.5666)
- 도착지: 전국 229개 시군구청 좌표
- 수집 시점: CSV의 `collected_at` 컬럼 참조

ORS는 도로망을 기반으로 예상 이동시간을 계산하며, 실시간 교통 상황을 반영한 이동시간과는 차이가 있을 수 있습니다.

## 3. 파일 구성

```text
seoul_driving_time/
├── README.md
├── data/
│   ├── raw/
│   │   └── city_halls_coordinates.csv
│   └── processed/
│       └── seoul_driving_time_ors.csv
└── src/
    └── collect_ors_driving_time.py
```

- `city_halls_coordinates.csv`: 시군구 코드 및 시군구청 좌표
- `collect_ors_driving_time.py`: ORS API를 이용한 자동차 이동시간 수집 코드
- `seoul_driving_time_ors.csv`: 시군구별 자동차 이동시간과 도로거리 결과

API 키는 `.env` 파일에서 관리하며 GitHub에 업로드하지 않습니다.

## 4. 전처리 결과

| 구분 | 지역 수 |
|---|---:|
| 전체 시군구 | 229 |
| 자동차 이동시간 수집 성공 | 226 |
| 육로 이동 불가 | 3 |
| 조회 실패 | 0 |
| 시군구 코드 중복 | 0 |

제주시, 서귀포시, 울릉군은 서울에서 자동차만으로 직접 이동할 수 없어 `not_drivable`로 처리했습니다.

성공적으로 수집한 226개 지역의 이동시간 및 도로거리에는 결측값이 없습니다.

## 5. 결과 데이터 컬럼

| 컬럼명 | 설명 |
|---|---|
| `region_code` | 시군구 코드 |
| `province` | 시도명 |
| `region` | 시군구명 |
| `driving_minutes` | 서울시청에서 해당 시군구청까지의 예상 자동차 이동시간(분) |
| `driving_km` | 자동차 경로의 도로거리(km) |
| `status` | 조회 상태 |
| `collected_at` | API 조회 일시 |

`status` 값은 다음과 같습니다.

- `success`: 이동시간 및 도로거리 조회 성공
- `not_drivable`: 자동차만으로 직접 이동할 수 없는 지역
- `failed`: API 조회 실패

이동시간은 분 단위 소수점 첫째 자리, 도로거리는 km 단위 소수점 둘째 자리로 반올림했습니다.

## 6. 분석 시 주의사항

1. 이동시간은 서울시청에서 각 시군구청까지의 예상 자동차 이동시간이며, 해당 지역 전체의 관광 접근성을 직접 나타내지는 않습니다.
2. 계산 결과에는 실시간 교통 체증, 출발 시간, 날씨, 도로 통제 등의 변동 요인이 충분히 반영되지 않을 수 있습니다.
3. 옹진군은 실제 관할 도서 지역이 아니라 인천에 위치한 옹진군청까지의 이동시간으로 계산되었습니다.
4. 신안군 등 도서 지역도 시군구청이 있는 지점까지의 경로를 기준으로 하며, 관할 지역 전체에 대한 접근성을 의미하지 않습니다.
5. 제주시, 서귀포시, 울릉군의 결측 이동시간은 0분이 아니라 육로 직접 이동이 불가능함을 의미합니다.
6. 개별 시군구청 좌표의 정확성과 실제 도로 접근 가능 여부는 추가적인 검증이 필요합니다.

## 7. 실행 방법

필요한 Python 라이브러리:

```bash
pip install pandas requests python-dotenv
```

`preprocessing/seoul_driving_time/.env` 파일에 ORS API 키를 설정합니다.

```dotenv
ORS_API_KEY=YOUR_API_KEY
```

프로젝트 최상위 디렉터리에서 다음 명령어를 실행합니다.

```bash
python preprocessing/seoul_driving_time/src/collect_ors_driving_time.py
```

스크립트는 기존 CSV에 저장된 성공 지역을 재요청하지 않으며, 미완료 지역을 이어서 수집합니다.

## 8. 출처 및 라이선스

경로 계산 결과는 openrouteservice에서 제공하며, 도로망 정보는 OpenStreetMap 데이터를 기반으로 합니다.

- openrouteservice: https://openrouteservice.org/
- openrouteservice 이용약관: https://openrouteservice.org/terms-of-service/
- OpenStreetMap: https://www.openstreetmap.org/
- OpenStreetMap 저작권 및 라이선스: https://www.openstreetmap.org/copyright
- Creative Commons BY-SA 4.0: https://creativecommons.org/licenses/by-sa/4.0/

출처 표기:

> Routing results © openrouteservice by HeiGIT. Map data © OpenStreetMap contributors.

ORS 운영진의 2026년 10월 안내에 따르면 API 결과에는 CC BY-SA 4.0 라이선스가 적용됩니다. 결과의 재사용 및 외부 배포 시 해당 라이선스와 서비스 이용약관을 준수해야 합니다.

본 데이터는 대학 수업의 비상업적 관광 데이터 분석 프로젝트를 위해 수집되었습니다. 원본 API 응답에서 이동시간과 도로거리를 추출하고 단위를 변환해 CSV로 정리했습니다.