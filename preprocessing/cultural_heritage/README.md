# 문화유산 수

국가유산청 공개 API의 지정·해제 기록으로 2023~2025년 연말 문화유산 지정·등록 건수를 재구성합니다. 인증키는 필요하지 않습니다.

## 실행

```bash
pip install -r preprocessing/cultural_heritage/requirements.txt
python preprocessing/cultural_heritage/src/collect_cultural_heritage.py
python preprocessing/cultural_heritage/src/preprocess_cultural_heritage.py
```

수집은 실행 당일 폴더에 저장합니다. 다른 날 수집한 자료는 전처리 파일의 `COLLECTION_DATE`를 맞춥니다.

## 입력·출력

- 지역 기준: `../region_code/data/processed/region_codes.csv`, `region_crosswalk.csv`
- 주소 보완: `../region_code/data/raw/legal_region_codes.txt`
- 원본: `data/raw/수집일/`의 공식 코드표·활용명세·전체 목록 응답·`details.jsonl`·수집 완료 기록
- 검증: 같은 raw 폴더의 `classification.csv`, `linked_heritage.csv`, `unmapped_heritage.csv`, `unknown_dates.csv`, `unknown_classification.csv`, `excluded_or_unclassified.csv`, `validation.json`
- 소재지 검토: `src/reference/region_overrides.csv`의 출처·근거와 `data/raw/수집일/web_review/`의 공식 자료
- 결과: `data/processed/cultural_heritage_annual_2023_2025.csv` 한 파일

## 처리 기준

- 국보·보물·사적·국가민속문화유산, 시도유형·기념물·민속문화유산·문화유산자료, 국가·시도등록문화유산을 포함합니다. 자연유산·무형유산은 분리해 집계 대상에서 제외합니다. 시도기념물 중 상세 분류가 자연유산인 기록도 제외합니다. 시도기념물의 대분류가 비어 있으면 문화·자연 여부를 추측하지 않고 분류 미정으로 남기며, 연말 수에 영향을 줄 수 있는 지역의 총수·시도지정 추정치는 결측으로 둡니다.
- 국가유산연계번호 한 개를 한 건으로 셉니다. 수량·면적을 건수로 사용하지 않으며, 지정구역·보호구역을 별도 합산하지 않습니다. 세부 구성요소마다 별도 연계번호가 있으면 각각의 지정·등록 건입니다.
- 제주 등명대는 상위 묶음 1건을 제외하고 소재지가 확인된 하위 등명대 6건만 집계합니다. 제외 근거는 `src/reference/parent_exclusions.csv`에 보존합니다.
- 연말까지 지정되고 연말에 아직 해제되지 않은 기록을 집계합니다. 같은 날 해제되면 그날부터 제외합니다. 해제 유산도 포함한 목록을 전부 수집합니다.
- 일자가 `19870000`·`19880700`처럼 일부만 기록되면 해당 연도·월의 범위로 판단하며 임의의 날짜를 만들지 않습니다. 연말 포함 여부가 명확한 기록은 집계합니다.
- 지정·해제 여부나 날짜를 확인할 수 없는 기록은 별도로 보존합니다. 해당 연도에 영향을 줄 수 있으면 그 지역의 관련 추정치를 결측으로 둡니다. `known_active_designations`는 날짜가 확인된 유효 기록 수입니다.
- 소재지·주소를 공통 시군구 코드로 연결하며 일반구는 상위 시에 합칩니다. 개편 지역은 법정동명으로 기존 기준 지역을 유일하게 확인할 수 있을 때만 연결합니다. 위치를 확정할 수 없는 기록은 제외 목록에 보존하고 광역단체별 미연결 건수를 표시합니다.
- 모든 결과는 `is_estimate=True`입니다. API의 현재 소재지·현재 분류와 남아 있는 지정·해제 이력을 이용한 재구성이므로 당시 소재지, 전체 재지정·승격 이력, 누락된 기록까지 복원한 공식 연말 통계는 아닙니다.
- 총수는 `cultural_heritage_count_estimate`이며 국가지정·시도지정·국가등록·시도등록 추정치를 별도 열로 제공합니다. `estimate_status`와 미확정 날짜·미연결 건수를 함께 확인해야 합니다.
- 전체 페이지·유산 ID·원본 해시를 확인한 뒤 집계합니다. 통신·응답 오류는 수집을 중단하며 0건으로 처리하지 않습니다. 저장된 응답은 재실행에 재사용하고 기존 CSV는 `archive/`에 보존합니다.

[공식 활용명세](https://www.khs.go.kr/html/HtmlPage.do?pg=/publicinfo/pbinfo3_0202.jsp&mn=NS_04_04_03)

## 최초 수집·검증 결과 (2026-11-03)

전체 목록 17,959건에서 자연·무형유산과 중복 상위 묶음을 구분한 문화유산은 15,677건입니다. 공식 문서·지자체 현황 및 후속 지정 기록을 확인한 47건과 주소 연결 보완을 반영해 15,634건을 공통 지역 코드에 연결했습니다. 남은 미연결 43건은 모두 2023년 이전에 해제되어 분석 기간의 집계에 영향을 주지 않습니다. 2023~2025년 연말 집계에 영향을 주는 미연결 기록은 0건입니다.

결과는 3개 연도 × 229개 지역의 687행입니다. 날짜·분류 문제로 총수가 결측인 행은 17개이며, 분류 미정 시도기념물 34건은 별도로 보존합니다. 원본 해시·고유번호·검토표의 지역 코드·연말 포함 경계·유형별 합계·결측 처리를 검증했습니다.

소재지 확인에는 [인천시 2024년 말 문화유산 현황](https://www.incheon.go.kr/culture/CU050201/2231412), [순천시 문화유산 현황](https://www.suncheon.go.kr/kr/info/0013/0002/?pageIdx=11), [제주도 지정문화재 현황](https://www.data.go.kr/data/15056262/fileData.do)을 사용했습니다. 항목별 출처와 판단 근거는 소재지 검토표에 기록했습니다.
