# 평균기온·강수량·강수일수

저장소 루트에서 실행한다. `preprocessing/.env`의 `SERVICE_KEY`에 [ASOS 일자료 서비스](https://www.data.go.kr/data/15059093/openapi.do) 인증키를 설정한다.

```bash
python3 -m pip install -r preprocessing/weather/requirements.txt
python3 preprocessing/weather/src/collect_weather.py
python3 preprocessing/weather/src/preprocess_weather.py
```

수집이 완료되어 있으면 전처리 명령만 실행한다. 원본·관측소 정보·수집일은 `data/raw/`에 보존한다.

## 결과

`data/processed/weather_annual_2023_2025.csv` 하나에 2023~2025년 **229개 지역 × 3년 = 687행**을 저장한다.

| 주요 열 | 의미 |
| --- | --- |
| year / region_code / province / region | 연도·공통 시군구 코드·지역명 |
| mean_temperature_c | 유효 일평균기온의 연평균(℃) |
| annual_precipitation_mm_estimate | 일강수량 합계 추정치(mm) |
| precipitation_days_estimate | 일강수량 **0.1mm 이상**인 날짜 수 추정치 |
| station_id / station_name | 대표 관측소 번호·이름 |
| external_station / distance_km | 외부 관측소 사용 여부·지역 기준점과의 거리 |
| temperature_valid_days / precipitation_blank_days | 기온 유효일 수·강수량 빈칸 일수 |
| quality_status | 완전성 기준과 강수 가정 적용 상태 |

## 처리 기준과 한계

- 지역은 2025년 말 공통 코드로 통일하고 일반구는 상위 시로 연결한다. 같은 관측소를 3개년 동안 사용한다.
- 관내 관측소를 우선하고, 자료가 부족하면 50km 이내의 인접 관측소를 사용한다. 현재 관내 85개 지역, 외부 대체 144개 지역이다.
- 기온은 연간 95% 이상·매월 80% 이상 유효할 때 관측값 평균을 제공한다. 보간하지 않으며, 기온 누락이 있는 결과는 별도로 표시한다.
- **강수량 빈칸은 0으로 가정한다.** 무강수와 결측을 구분할 수 없어 강수량·강수일수는 추정치이며, 빈칸 일수를 함께 확인해야 한다. 날짜 자체가 빠진 해는 강수 지표를 결측으로 둔다.
- 지역 기준점은 기상청의 2026년 좌표 자료를 2025년 지역 단위로 연결한 것이다. 일부 지역은 구·행정동 좌표 평균을 사용하며 결과에 방법을 표시한다.
- 고도·지형 차이는 보정하지 않았다. 외부 관측소 값은 지역의 대리 지표이며 시군구 전체의 면적 평균이 아니다.

원본 해시·날짜·중복·지역 연결과 사용 관측소의 지표 재계산을 검증했다. 기존 결과는 재실행 시 `data/raw/archive/`에 보존한다.
