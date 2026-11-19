# 전국 관광자원 수 수집·전처리 코드

## 사용방법

[한국관광공사 국문 관광정보 서비스](https://www.data.go.kr/data/15101578/openapi.do)를 활용 신청하고 `preprocessing/.env`에 `API_KEY` 또는 `TOUR_API_KEY`를 설정한다.

```sh
python3 -m pip install -r requirements.txt
python3 src/collect_resources.py
python3 src/preprocess_resources.py
```


## 출력

`data/raw/tourism_resource_raw.csv`에 전체 목록을 저장한다. 분류·법정동 코드표, 분석 분류표도 `data/raw/`에 저장한다. 전체 응답 페이지·샘플·수집일은 수집 시각별 폴더에 보존한다.

`data/processed/tourism_resource_counts.csv`의 열:

- `region_code`, `region`: 시군구 코드·이름. 일반구 소재 자원은 상위 시에 합산
- `total_resource_count`: 자연·문화·역사·레저·쇼핑의 중복 없는 합계
- `nature_count`, `culture_count`, `history_count`, `leisure_count`: 유형별 수
- `shopping_count`: 쇼핑시설 수
- `collected_at`, `definition`: 수집 시각·결과 정의

콘텐츠 ID 기준으로 집계하며 숙박·음식점·축제는 제외한다. 여행코스와 유형을 확정하기 어려운 항목은 `unclassified.csv`에 기록한다. `excluded.csv`, `duplicate_contentids.csv`, `unmatched_regions.csv`, `region_crosswalk.csv`, `validation.json`에 검증 내역을 저장한다. 코드로 연결하지 못한 항목은 주소 시작부분이 공식 코드표의 시도·시군구명과 정확히 일치하고 연결 지역이 유일할 때만 보정하며 원본 지역코드를 유지한다. `recovered_regions.csv`에 보정 내역을 남긴다. 집계 대상의 지역 누락이 남으면 최종 집계를 차단한다.

CSV는 `utf-8-sig`로 저장한다. 기존 고정 파일은 `archive/`에 보존한다. 이전 결과가 남아 있다면 수집일과 검증 상태를 함께 확인한다.

최신 공식 명세의 `KorService2`, `lclsSystmCode2`, `ldongCode2`, `areaBasedList2`를 사용한다. 실제 조회된 코드표의 코드·명칭으로 분석 분류표를 생성하며 구 지역·서비스분류코드는 사용하지 않는다.

결과는 **수집일 기준 TourAPI 등록 관광자원 수**이며 2023~2025년 당시 값으로 사용할 수 없었다(API 자체 미제공).
