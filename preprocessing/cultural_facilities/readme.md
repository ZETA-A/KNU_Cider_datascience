# 전국 문화기반시설 수

```bash
python3 -m pip install -r preprocessing/cultural_facilities/requirements.txt
python3 preprocessing/cultural_facilities/src/preprocess_cultural_facilities.py
```

저장소 루트에서 실행한다.

## 결과

| 열 | 의미 |
| --- | --- |
| year | 자료 기준연도 |
| region_code | 공통 시군구 5자리 코드 |
| province / region | 공통 시도·시군구명 |
| cultural_facility_count | 아래 9개 유형 수의 합계 |
| national_library_count | 국립도서관 수 |
| public_library_count | 공공도서관 수 |
| museum_count | 박물관 수 |
| art_museum_count | 미술관 수 |
| community_culture_center_count | 생활문화센터 수 |
| arts_center_count | 문예회관 수 |
| local_culture_center_count | 지방문화원 수 |
| culture_house_count | 문화의집 수 |
| literature_museum_count | 문학관 수 |


## 원본 예외와 검증

- 2023년 문학관의 `완산구`는 주소의 전주시로, 2024년 문예회관의 `거창읍`은 주소의 거창군으로 연결한다. 세종의 빈 시군구는 세종특별자치시로 연결하고 지방문화원 시군구의 괄호 설명은 제거한다.
- 2025년 돌곶이 생활예술문화센터는 광진구 → 성북구, 성수문화복지회관은 성북구 → 성동구로 보정한다. [성북구청 안내](https://www.sb.go.kr/www/selectBbsNttView.do?bbsNo=41&integrDeptCode=&key=6350&nttNo=9499345&pageIndex=225&searchCnd=&searchCtgry=&searchKrwd=), [성동구 시설 안내](https://www.sd.go.kr/main/contents.do?key=1447).
- 그 외 시군구와 주소가 다른 행은 3개년 합계 34건이다. 지방문화원에는 주소가 다른 도시와 뒤섞인 행이 많으므로 주소로 일괄 재배정하지 않는다. 한예종문화의집의 재단 주소와 강좌 장소도 다르므로 원본 서초구를 유지한다. [2023년 재단 강좌 안내](https://www.kartsfund.kr/load.asp?cate=%EA%B5%90%EC%9C%A1&idx=10&state=%EB%A7%88%EA%B0%90&subPage=510.view). 지역별 수는 원본 시군구 열의 남은 오류 영향을 받을 수 있다.
- 2023년 생활문화센터의 군위군·영양군 각 1행은 연번·지역만 있고 시설명이 비어 있다. 공식 총람의 생활문화센터 합계 189개에 포함되는 원본 연번으로 각각 1개를 유지한다. 시설별 중복·실재 여부까지 확인할 수 없는 한계가 있다.
- 2023년 연동문화의집은 이름과 주소가 같은 두 행을 1개로 정리한다. 다른 이름 또는 다른 유형이 같은 주소를 쓰는 것만으로는 합치지 않는다. 이름은 같고 주소가 다르면 오류로 중단한다.
- 필수 시트·기준일·필드와 지역 연결을 확인하고, 유형별 원본 건수와 최종 합계를 대조한다. 지역 연결 실패를 0으로 처리하지 않는다. 전체 시트가 정상 로드된 후 명부에 없는 지역·유형 조합만 0으로 채운다.

| 연도 | 중복 정리 전 | 최종 시설 수 |
| --- | ---: | ---: |
| 2023 | 3,248 | 3,247 |
| 2024 | 3,294 | 3,294 |
| 2025 | 3,337 | 3,337 |

2023년 공식 총계와 1개 차이는 연동문화의집 중복 정리 때문이다. [문체부 2023 전국 문화기반시설 총람](https://www.mcst.go.kr/site/s_policy/dept/deptView.jsp?pDataCD=0417000000&pSeq=1818).
