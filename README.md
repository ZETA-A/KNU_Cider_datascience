# KNU_Cider_datascience

강원대학교 데이터분석 사이다팀

관광·인구·교통·기상 데이터를 수집하고 분석에 사용할 수 있도록 전처리합니다.

## 폴더 구조

```text
preprocessing/                 # 데이터 수집·전처리
├── accommodations/            # 숙박업소 연말 추정치·신규·폐업·업태별 수
├── bus_terminal/              # 시군구별 버스 터미널 수
├── coastal/                   # 시군구별 해안 여부
├── cultural_facilities/       # 문화기반시설 총수·유형별 수
├── festivals/                 # 연간 개최 예정 축제 수
├── highway_ic/                # 시군구별 고속도로 IC 수·최근접 IC 직선거리
├── population/                # 연도별 12월 총인구
├── rail/                      # 철도역 수집·KTX/SRT 운행 여부·기준역 연결 소요시간
├── region_code/               # 공통 시군구 코드·일반구 연결표
├── restaurants/               # 음식점 연말 추정치·신규·폐업·업태별 수
├── tourism_analysis/          # 방문자 수 수집·일별·월별·연간 집계
├── tourism_resources/         # 수집일 기준 관광자원 총수·유형별 수·쇼핑시설 수
└── weather/                   # 연평균기온·연간 강수량 추정치·강수일수 추정치
```

각 데이터의 실행 방법과 집계 기준은 해당 폴더의 README를 참고하세요. 연도별 자료와 수집일 기준 자료가 함께 있으므로 분석할 때 기준 시점을 확인해야 합니다.
