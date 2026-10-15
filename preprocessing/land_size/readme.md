# 전국 시군구 면적 전처리 코드

## 사용방법

[국토교통부 지적통계](https://stat.molit.go.kr)에서 지적통계연보 zip을 받아 `data/raw/`에 둔다(파일명에 `지적통계` 포함). 시군구 코드는 공통 모듈 `preprocessing/region_code`의 연결표를 사용한다.

저장소 루트에서 실행한다.

```sh
python3 -m pip install -r preprocessing/land_size/requirements.txt
python3 preprocessing/land_size/src/preprocess_land_size.py
```

## 출력

`data/processed/land_size.csv`의 열:

- `region_code`, `region`: 시군구 코드·이름
- `area_km2`: 면적(㎢). 지적통계 등록지 면적이며 일반구는 상위 시에 합산

## 처리 방식

지적통계연보의 시도별 `(도표)` 파일 첫 시트('구·군별 면적 및 지번수')에서 '합계' 셀을 찾아 그 열의 시군구명과 오른쪽 열의 면적(㎡)을 읽는다. 일반구(수원시 장안구 등)는 상위 시로 면적을 합산하고, 시 합계행(`(계)`)은 중복을 피해 제외한다. 시도·시군구 이름은 `preprocessing/region_code`의 `find_region`으로 코드에 연결한다. 면적은 ㎡를 ㎢로 변환한다. 기준일은 2025년 12월이며 `data/`는 커밋하지 않는다.
