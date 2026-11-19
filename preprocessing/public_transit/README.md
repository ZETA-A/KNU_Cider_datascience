# 대중교통 소요시간

서울시청에서 전국 시·군·구청까지 카카오가 반환한 경로 중 최소 소요시간을 수집합니다. 출발 시각은 지정하지 않습니다.

## 실행

```bash
pip install -r preprocessing/public_transit/requirements.txt
python preprocessing/public_transit/src/collect_public_transit.py
```

`preprocessing/.env`에 `KAKAO_REST_API_KEY`를 설정합니다. 카카오맵 API 사용 설정이 필요합니다.

## 입력·출력

- 지역 기준: `../region_code/data/processed/region_codes.csv`
- 청사 좌표: 카카오 장소 검색으로 조회하고 `data/raw/city_halls.csv`에 저장
- 원본: `data/raw/places/`, `data/raw/routes/`에 조회 조건·응답·수집 시각 저장
- 결과: `data/processed/public_transit_from_seoul.csv`

주요 열은 지역 코드·지역명, `public_transit_minutes_from_seoul`(분), 환승 수, 경로 유형, 수집 시각, `collection_status`, `provider_status`입니다.

## 처리 기준

- 총 소요시간 → 환승 수 → 응답에 포함된 도보 시간 순으로 경로를 선택합니다. 도보 시간은 제공된 WALKING 단계의 합입니다.
- 청사 후보의 이름과 주소를 공통 지역 코드로 검증합니다. 후보가 없거나 여러 개면 결측으로 남깁니다.
- `NO_RESULTS`는 카카오 조회 결과 없음이며, 실제 대중교통 부재를 뜻하지 않습니다. 인증·통신 오류는 수집을 중단하며 0으로 대체하지 않습니다.
- 버스·지하철 중심의 반환 후보를 비교하므로 KTX 등을 포함한 전국 최단시간 지표로 사용할 수 없습니다.
- 수집 시점 조회 결과이며 2023~2025년 당시 값이 아닙니다. 서울행 역방향 시간도 아닙니다.
- API별 하루 500회로 제한하고 저장된 응답을 재사용합니다. 카카오맵 무료 쿼터는 계정의 최초 활성화 앱에 적용되므로 해당 앱인지 확인해야 합니다. 유료 전환은 수행하지 않습니다.
- 기존 CSV는 같은 폴더의 `archive/`에 보존합니다. 조회 조건이 달라진 원본도 raw/archive/에 보존합니다. 새 시점 재수집은 별도 raw 폴더를 지정합니다.

[카카오맵 API](https://developers.kakao.com/docs/ko/kakaomap/rest-api) · [무료 쿼터](https://developers.kakao.com/docs/ko/getting-started/quota)

## 최초 수집 결과 (2026-11-02)

229개 지역 중 정상 경로 110개, 카카오 결과 없음 115개, 청사 미확정 3개, 도착 정류장 연결 실패 1개입니다. 청사 미확정은 기존 코드 기준 인천 중구·동구·옹진군이며, 정류장 연결 실패는 화천군입니다. 지역 중복·최소시간 선택·실패 값 결측 보존을 검증했습니다. 전국 분석 지표로 사용하기에는 누락이 많아 자료 보완이 필요합니다.
