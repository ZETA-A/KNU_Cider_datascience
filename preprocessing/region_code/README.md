# 공통 시군구 코드

행정표준코드관리시스템의 법정동코드와 생성·폐지일을 수집해 2025년 12월 31일 기준 지역 코드를 만든다. 다른 데이터셋의 코드가 없을 때 이 코드표를 사용한다.

## 실행

저장소 루트에서 실행한다. API 키는 필요하지 않다.

```bash
python3 -m pip install -r preprocessing/region_code/requirements.txt
python3 preprocessing/region_code/src/collect_region_codes.py
python3 preprocessing/region_code/src/preprocess_region_codes.py
```

기준일은 `src/preprocess_region_codes.py`의 `REFERENCE_DATE`에서 설정한다. 기본값은 분석 지역을 일관되게 연결하기 위한 2025년 말이며, 2023·2024년 당시 행정구역을 그대로 재현하는 표는 아니다.

## 결과

- `data/processed/region_codes.csv`: 일반구를 제외한 기준 지역 229개. `region_code, province, region, reference_date`.
- `data/processed/region_crosswalk.csv`: 일반구 35개를 포함한 연결표 264개. `source_region_code, province, source_region, region_code, region, reference_date`. 일반구의 `region_code`는 상위 시 코드다.

코드는 10자리 법정동코드의 앞 5자리인 시군구 코드이며 문자열로 읽는다. 다른 체계의 행정기관 코드·통계 코드를 그대로 대체하는 번호가 아니다.

## 다른 데이터셋에서 사용

저장소 루트에서 실행하는 Python 코드에서 다음과 같이 사용한다.

```python
from preprocessing.region_code.src.region_lookup import link_regions

result = link_regions(df, province_column="시도", region_column="시군구")
```

원래 열과 행을 보존하고 `region_code`, `matched_region`을 추가한다. 시도와 시군구를 함께 비교하므로 서로 다른 시도의 중구를 구분한다. 수원시 장안구 등 일반구는 상위 시로 연결한다. 시도 약칭과 강원도·전라북도 명칭을 정규화하고, 경상북도 군위군은 기준일의 대구광역시 군위군에 연결한다.

연결하지 못한 지역은 기본적으로 오류를 발생시킨다. 검토용으로 `require_complete=False`를 쓰면 해당 행의 추가 열이 결측값으로 남는다. 주소에서 시군구를 추출하는 작업은 개별 데이터셋에서 수행한다. 코드가 이미 있는 자료는 연결표의 `source_region_code`로 병합할 수 있다.

## 원본·검증·한계

공식 출처: https://www.code.go.kr/stdcode/regCodeL.do

`data/raw/`에 원본 전체 코드표(CP949), 시군구 생성·폐지일 CSV, 수집 시각과 SHA-256을 보존한다. 전처리는 원본 해시와 수집 건수를 확인한 뒤 코드 중복, 날짜 형식, 일반구의 상위 시 연결을 검증한다. 수집 실패는 빈 코드표로 저장하지 않는다. HTML 응답은 저장하지 않는다. 재실행 시 기존 파일은 `data/raw/archive/`에 보존한다.

공식 조회에서 생성일이 빈 코드는 과거 시작일을 확인할 수 없다. 폐지 코드인데 폐지일이 없는 항목은 제외한다. 현재 조회 자료에 남지 않은 과거 코드까지 완전하게 복원한다고 보장할 수 없다. 2026년 신설 지역처럼 기준일과 다른 경계는 이 표로 자동 추정하지 않고 원자료 주소·변경 내역을 확인해야 한다.
