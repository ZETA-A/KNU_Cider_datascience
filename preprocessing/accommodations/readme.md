# 숙박업소 수 전처리

## 실행

`preprocessing/accommodations/`에서 실행한다.

```bash
python3 -m pip install -r requirements.txt
python3 src/preprocess_accommodations.py
```

입력은 `data/raw/문화_숙박업.csv`이며 CP949로 읽는다.

여관·여인숙·일반호텔·관광호텔·생활숙박·기타·휴양콘도 등 파일의 모든 업태를 포함하며, 업태 빈값도 제외하지 않는다.

공식 코드표는 공통 `../region_code/data/raw/`의 `region_code_dates.csv`, `legal_region_codes.txt`를 사용한다. 갱신이 필요할 때만 `python3 ../region_code/src/collect_region_codes.py`를 실행한다.

## 출력

완료 파일은 `data/processed/accommodation_annual_2023_2025.csv` 이다.

| 컬럼 | 의미 |
|---|---|
| year | 2023~2025년 |
| region_code | 2025년 말 기준 법정 시군구 코드 앞 5자리. 문자열로 읽기 |
| region | 시군구명. 일반구는 상위 시에 합산 |
| accommodation_count | 그해 연말 존속을 확인할 수 있는 인허가 항목 수. 보수적 추정치 |
| new_accommodation_count | 해당 연도 인허가일이 기록된 항목 수 |
| closed_accommodation_count | 해당 연도 폐업일이 기록된 항목 수 |
| accommodation_growth_rate | 전년도 연말 보수적 추정치 대비 변화율(%). 전년도 0이면 빈값 |
| uncertain_accommodation_count | 해당 연말 존속 여부를 확정할 수 없어 추정치에서 제외한 항목 수 |


| 공식 업태 | 연말 업소 수 컬럼 |
|---|---|
| 여관업 | inn_count |
| 숙박업(생활) | residential_lodging_count |
| 여인숙업 | small_inn_count |
| 일반호텔 | general_hotel_count |
| 관광호텔 | tourist_hotel_count |
| 숙박업 기타 | other_accommodation_count |
| 휴양콘도미니엄업 | resort_condominium_count |
| 미기재 | unclassified_accommodation_count |



## 검증과 한계

실제 파일은 58,840건이며 관리번호 중복은 0건이다. 지역 미확인 0건, 날짜 검토 대상 97건이다. 최초 실행 결과는 아래와 같다.

| 연도 | 연말 보수적 추정치 | 신규 인허가 | 폐업 신고 | 연말 불확실 건수 |
|---|---:|---:|---:|---:|
| 2023 | 29,901 | 969 | 741 | 89 |
| 2024 | 30,215 | 935 | 621 | 89 |
| 2025 | 30,717 | 1,069 | 567 | 89 |