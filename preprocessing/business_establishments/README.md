# 사업체 수

저장소 루트에서 실행:

```bash
pip install -r preprocessing/business_establishments/requirements.txt
python3 preprocessing/business_establishments/src/preprocess_business_establishments.py
```

입력은 `raw/2023/`, `raw/2024/`의 광역단체별 Excel 원본 각 17개다. KOSIS 온라인간행물의 전국사업체조사 「시군구별 산업세세분류별 현황」 자료를 사용한다. 폴더명은 조사 실시연도가 아닌 기준연도다.

`전산업`의 총사업체수와 산업 대분류 A~S의 사업체수를 사용한다. 중분류 이하 행은 합산하지 않는다. 원본의 지역·산업 결합 코드는 법정동 코드와 다르므로 시도·시군구명과 원본 코드의 상하위 관계를 확인해 공통 지역 코드에 연결한다. 일반구는 상위 시 합계와 대조한 뒤 시 합계만 사용하며, 총수와 각 대분류의 광역단체 합계도 검증한다. 지역·분류 누락, 중복, 합계 불일치는 오류로 처리한다. 대분류의 원본 빈칸·비공개 표시는 결측으로 보존하며 0으로 바꾸거나 차액으로 복원하지 않는다. 값이 모두 있으면 합계 일치를, 결측이 있으면 확인된 값의 합이 상위 합계를 넘지 않는지 확인한다.

결과는 `data/processed/business_establishments_annual_2023_2024.csv` 하나이며 `year, region_code, province, region`, 총수 `business_establishment_count`와 아래 대분류 19개 열을 가진다. 분류는 각 기준연도 원본을 따르므로 연도별 비교 시 산업분류 개정 영향을 고려해야 한다. 지역 기준은 `../region_code/data/processed/`의 공통 229개 지역이다. 2025년 기준 자료는 미공표이므로 결과에 포함하지 않는다. 원본은 수정하지 않으며 이전 결과는 `data/processed/archive/`에 보존한다.

[KOSIS 온라인간행물](https://kosis.kr/publication/publicationThema.do)

| 코드 | 대분류 | CSV 열 |
|---|---|---|
| A | 농업·임업·어업 | `agriculture_forestry_fishing_count` |
| B | 광업 | `mining_count` |
| C | 제조업 | `manufacturing_count` |
| D | 전기·가스·증기·공기조절 공급업 | `electricity_gas_steam_count` |
| E | 수도·하수·폐기물 처리·원료 재생업 | `water_waste_recycling_count` |
| F | 건설업 | `construction_count` |
| G | 도매·소매업 | `wholesale_retail_count` |
| H | 운수·창고업 | `transport_storage_count` |
| I | 숙박·음식점업 | `accommodation_food_count` |
| J | 정보통신업 | `information_communication_count` |
| K | 금융·보험업 | `finance_insurance_count` |
| L | 부동산업 | `real_estate_count` |
| M | 전문·과학·기술 서비스업 | `professional_scientific_technical_count` |
| N | 사업시설 관리·사업 지원·임대 서비스업 | `business_support_rental_count` |
| O | 공공행정·국방·사회보장 행정 | `public_administration_count` |
| P | 교육 서비스업 | `education_count` |
| Q | 보건업·사회복지 서비스업 | `health_social_work_count` |
| R | 예술·스포츠·여가 관련 서비스업 | `arts_sports_recreation_count` |
| S | 협회·단체·수리·기타 개인 서비스업 | `other_services_count` |
