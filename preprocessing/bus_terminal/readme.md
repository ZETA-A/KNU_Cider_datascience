# 전국 버스 터미널 수 수집·전처리 코드

## 사용방법

[카카오 개발자](https://developers.kakao.com)에서 REST API 키를 발급하고 `preprocessing/.env`에 `KAKAO_REST_API`를 설정한다. 시군구 코드는 공통 모듈 `preprocessing/region_code`의 코드표(`region_codes.csv`, `region_crosswalk.csv`)를 사용하므로 해당 모듈이 저장소에 있어야 한다.

저장소 루트에서 실행한다.

```sh
python3 -m pip install -r preprocessing/bus_terminal/requirements.txt
python3 preprocessing/bus_terminal/src/collect_bus.py
python3 preprocessing/bus_terminal/src/preprocess_bus.py
```

카카오 응답은 `data/interim`에 캐시되어 재실행이 빠르다.

## 출력

`data/processed/bus_terminal.csv`의 열:

- `region_code`, `region`: 시군구 코드·이름. 일반구 소재는 상위 시에 합산
- `bus_terminal_count`: 버스 터미널 수. 카카오 '버스터미널' 분류 중 명칭에 '터미널' 포함

## 매핑 방식

버스 터미널에는 시군구 정보가 없어 카카오 '버스터미널' 분류 POI를 지역별로 수집하고, 좌표를 `coord2regioncode`로 시도·시군구 이름으로 바꾼 뒤 `preprocessing/region_code`의 `link_regions`로 코드에 연결한다. 카카오가 광주를 `전남광주통합특별시`로 주는 표기와 기준일 이후 신설된 일반구(화성시 만세구 등)는 상위 시로 정규화한 뒤 연결한다. 결과는 수집일 기준 카카오 등록 터미널 수이며 2023~2025년 당시 값과는 다를 수 있다. CSV는 `utf-8-sig`로 저장하고 `data/`는 커밋하지 않는다.
