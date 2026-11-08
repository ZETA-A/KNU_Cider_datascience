# 전국 시군구 지하철역 수 전처리 코드

## 사용방법

[전국도시철도역사정보표준데이터](https://www.data.go.kr/data/15013205/standard.do)에서 역사정보 xlsx를 받아 `data/raw/`에 둔다(파일명에 `도시철도역사` 포함). 시군구 코드는 공통 모듈 `preprocessing/region_code`의 연결표를 사용한다.

저장소 루트에서 실행한다.

```sh
python3 -m pip install -r preprocessing/subway/requirements.txt
python3 preprocessing/subway/src/preprocess_subway.py
```

## 출력

`data/processed/subway.csv`의 열:

- `region_code`, `region`: 시군구 코드·이름
- `subway_station_count`: 지하철역 수. 환승역은 1개로 중복 제거

## 처리 방식

역사도로명주소에서 시도·시군구를 추출해 `preprocessing/region_code`의 `find_region`으로 코드에 연결한다. 시도가 생략된 주소는 운영기관으로 보완하고(구리도시공사→구리시, 대구교통공사→대구·경산), 원본 오타(춘춘시→춘천시, 시승시→시흥시)와 자치구 개명(인천 남구→미추홀구)을 보정한다. 환승역은 `(역사명, 시군구)` 기준으로 중복 제거한다. 광역철도(한국철도공사 광역전철·공항철도·신분당선 등)를 포함한 도시철도 표준데이터 전체이며 기준일은 2026년 6월 30일이다. `data/`는 커밋하지 않는다.
