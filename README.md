# KNU_Cider_datascience

강원대학교 데이터분석 사이다팀

관광·인구·교통·기상 데이터를 수집·전처리하고, 예측 모델과 군집화로 지역 특성을 분석합니다.

## 폴더 구조

전처리와 작성자별 분석 작업물을 아래와 같이 관리합니다.

```text
KNU_Cider_datascience/
├── preprocessing/                 # 데이터 수집·전처리
│   ├── main.py                    # 전처리 실행·최종 CSV 취합
│   ├── .env.example               # 공통 API 키 설정 예시
│   ├── functions/                 # 실행 목록·결과 복사 함수
│   ├── result/                    # 취합된 최종 CSV
│   ├── accommodations/            # 숙박업소 연말 추정치·신규·폐업·업태별 수 — ZETA-A
│   ├── bus_terminal/              # 시군구별 버스 터미널 수 — mausike
│   ├── business_establishments/   # 2023~2024년 사업체 총수·산업 대분류별 수 — ZETA-A
│   ├── coastal/                   # 시군구별 해안 여부 — a01056228470-lang
│   ├── cultural_facilities/       # 문화기반시설 총수·유형별 수 — ZETA-A
│   ├── cultural_heritage/         # 지정·해제 이력으로 재구성한 문화유산 연말 수 추정치 — ZETA-A
│   ├── festivals/                 # 연간 개최 예정 축제 수 — ZETA-A
│   ├── highway_ic/                # 시군구별 IC 수·최근접 IC 직선거리 — a01056228470-lang
│   ├── land_size/                 # 시군구별 지적통계 등록지 면적 — mausike
│   ├── population/                # 연도별 12월 총인구 — ZETA-A
│   ├── public_transit/            # 서울시청 → 시군구청 대중교통 최소 반환 소요시간 — ZETA-A
│   ├── rail/                      # 철도역 수집·KTX/SRT 분류·기준역 연결 소요시간 — Park-JUNHYUK
│   ├── region_code/               # 공통 시군구 코드·일반구 연결표 — ZETA-A
│   ├── restaurants/               # 음식점 연말 추정치·신규·폐업·업태별 수 — ZETA-A
│   ├── seoul_bound_buses/         # 지방 → 서울 고속·시외버스 예정 배차표 건수 — ZETA-A
│   ├── seoul_driving_time/        # 서울시청 → 시군구청 자동차 예상시간·도로거리(ORS) — a01056228470-lang
│   ├── subway/                    # 시군구별 도시·광역철도역 수·환승역 중복 제거 — mausike
│   ├── tourism_analysis/          # 방문자 수 수집·일별·월별·연간 집계 — ZETA-A
│   ├── tourism_resources/         # 수집일 기준 관광자원 총수·유형별 수·쇼핑시설 수 — ZETA-A
│   └── weather/                   # 연평균기온·연간 강수량·강수일수 추정치 — ZETA-A
└── model/                         # 작성자별 모델·분석 보고서
    ├── SeungHyeon/                # 군집화·시각화·전국 지역 비교 웹 — 김승현
    └── daehun/                    # Random Forest 방문자 예측·유사 지역 비교 — 대훈
```

## 사용 시 참고

각 데이터의 실행 방법과 집계 기준은 해당 폴더의 README 또는 실행 코드를 참고하세요. 공통 지역 코드는 `preprocessing/region_code/`에서 관리하며, 일반구는 상위 시에 연결합니다.

## 결과 취합

저장소 루트에서 `python3 preprocessing/main.py`를 실행합니다. 최종 CSV가 있으면 바로 `preprocessing/result/`에 복사하고, 없으면 해당 폴더의 기존 전처리를 실행합니다. 원본 누락·실패는 표시한 뒤 다음 모듈을 진행하며, 마지막에 처리 결과를 출력합니다. 일부 모듈만 처리하려면 `python3 preprocessing/main.py population weather`처럼 폴더명을 지정합니다.

각 모듈의 종속성은 해당 `requirements.txt`를 사용합니다. API 키는 `preprocessing/.env.example`을 참고해 `preprocessing/.env`에 설정합니다. 기존 로컬 키는 공통 파일에 옮겼으며 수집 코드도 이 경로를 읽습니다. 키 값과 `result/archive/`는 Git에서 제외하고, `result/`의 최종 CSV는 저장소에 포함합니다.

API 재수집은 각 모듈의 수집 코드를 별도로 실행합니다. 수집·전처리가 합쳐진 `public_transit`, `seoul_driving_time`은 기존 결과만 취합하고 없으면 별도 실행을 안내합니다. 검토용 CSV는 취합하지 않으며, 기존 원본·결과는 유지합니다. 취합본이 바뀌거나 원본 결과가 사라지면 이전 취합본은 `result/archive/`에 보관합니다. 누락·실패가 있으면 종료 코드는 1이며 성공한 결과는 정상적으로 복사됩니다.

## 모델과 분석 보고서

작성자별 작업물은 [`model/`](model/)에서 확인합니다. 김승현의 [지역 비교 웹·분석 보고서](model/SeungHyeon/)와 대훈의 [Random Forest 방문자 예측·유사 지역 비교](model/daehun/)를 제공합니다. 실행 방법과 결과는 각 폴더의 README를 참고하세요.
