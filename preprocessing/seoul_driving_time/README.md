# 서울 기준 자동차 이동시간 전처리

## 데이터 출처
- 카카오모빌리티 자동차 길찾기 API
- 시군구청 좌표: highway_ic 전처리에서 수집한 좌표 데이터
- 지역 코드: 공통 시군구 코드 229개 (2025-12-31 기준)

## 전처리 방법
서울시청 인근을 출발지, 각 시군구청을 목적지로 설정하여 자동차 예상 이동시간과 도로거리를 수집했습니다.

- 전체 지역: 229개
- 경로 조회 성공: 226개
- 자동차만으로 이동할 수 없는 지역: 3개 (제주시, 서귀포시, 울릉군)
- 이동시간 단위: 분
- 도로거리 단위: km

## 실행 방법

필요 라이브러리:
- pandas
- requests
- python-dotenv

카카오 REST API 키를 발급받고 `seoul_driving_time/.env` 파일에 다음과 같이 입력합니다.

KAKAO_REST_API_KEY=본인의_API_키

프로젝트 최상위 폴더에서 실행합니다.

py preprocessing/seoul_driving_time/src/collect_driving_time.py

## 결과 파일
data/processed/seoul_driving_time.csv

주요 컬럼:
- region_code: 지역 코드
- province: 시도
- region: 시군구
- driving_minutes: 예상 자동차 이동시간(분)
- driving_km: 도로거리(km)
- status: 경로 조회 상태
- collected_at: 조회 시각

## 한계
- 자동차 이동시간은 조회 시각과 교통 상황에 따라 달라질 수 있습니다.
- 시군구청을 기준으로 계산했기 때문에 개별 관광지까지의 이동시간과는 차이가 있습니다.
- 옹진군청은 인천 미추홀구에 있어 옹진군 관할 섬까지의 이동시간을 나타내지 않습니다.
- API 응답 데이터의 저장 및 외부 공유는 제공자의 이용 조건을 확인해야 합니다.