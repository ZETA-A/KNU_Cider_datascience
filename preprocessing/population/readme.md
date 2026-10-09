# 총인구

저장소 루트에서 실행:

```bash
python3 preprocessing/population/src/preprocess_population.py
```

입력은 `data/raw/`의 CP949 CSV다. 결과는 `data/processed/population_annual_2023_2025.csv` 하나이며, `year, region_code, province, region, population` 열을 가진다. `population`은 각 연도 12월의 원본 총인구수다. 월별 인구의 합계나 연평균이 아니다
