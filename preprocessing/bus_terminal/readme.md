# 전국 버스 터미널 수 수집·전처리 코드

## 사용방법

[카카오 개발자](https://developers.kakao.com)에서 REST API 키를 발급하고 `.env`에 `KAKAO_REST_API`를 설정한다.

```sh
python3 -m pip install -r requirements.txt
python3 src/collect_region_codes.py
python3 src/collect_bus.py
python3 src/preprocess_bus.py
```

`collect_region_codes.py`는 [행정표준코드관리시스템](https://www.code.go.kr/stdcode/regCodeL.do)의 공식 법정동코드 전체자료를 받아 기준일(`20251231`) 시점의 229개 시군구 공용 조인키 `data/raw/region_codes.csv`를 생성한다(최초 1회, 인증키 불필요). 카카오 응답은 `data/interim`에 캐시되어 재실행이 빠르다.

## 출력

`data/processed/bus_terminal.csv`의 열:

- `region_code`, `region`: 시군구 코드·이름. 일반구 소재는 상위 시에 합산
- `bus_terminal_count`: 버스 터미널 수. 카카오 '버스터미널' 분류 중 명칭에 '터미널' 포함

버스 터미널에는 시군구 정보가 없어 카카오 '버스터미널' 분류 POI를 지역별로 수집하고, 좌표를 법정동 시군구코드로 변환해 공식 코드표에 매핑한다. 결과는 수집일 기준 카카오 등록 터미널 수이며 2023~2025년 당시 값과는 다를 수 있다. CSV는 `utf-8-sig`로 저장하고 `data/`는 커밋하지 않는다.
