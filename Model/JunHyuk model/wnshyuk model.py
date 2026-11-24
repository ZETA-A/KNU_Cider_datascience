import os
import platform
import re
import glob

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.linear_model import LinearRegression

POPULATION_DATA_PATH = 'preprocessing/population/data/processed/population_annual_2023_2025.csv'
ACCOMMODATION_DATA_PATH = 'preprocessing/accommodations/data/raw/문화_숙박업.csv'
RAIL_STATION_DATA_PATH = 'preprocessing/rail/data/process/station_classification.csv'

TARGET_YEAR = 2025

PROV_MAP = {
    '강원': '강원특별자치도', '경기': '경기도',
    '경상남': '경상남도', '경남': '경상남도',
    '경상북': '경상북도', '경북': '경상북도',
    '광주': '광주광역시', '대구': '대구광역시', '대전': '대전광역시',
    '부산': '부산광역시', '서울': '서울특별시', '세종': '세종특별자치시',
    '울산': '울산광역시', '인천': '인천광역시',
    '전라남': '전라남도', '전남': '전라남도',
    '전라북': '전북특별자치도', '전북': '전북특별자치도',
    '제주': '제주특별자치도',
    '충청남': '충청남도', '충남': '충청남도',
    '충청북': '충청북도', '충북': '충북',
}

GWANGJU_GU = {'동구', '서구', '남구', '북구', '광산구'}

INCHEON_MERGE = {
    '서구': '서구(서해+검단)', '서해구': '서구(서해+검단)', '검단구': '서구(서해+검단)',
    '중구': '중구·동구(제물포+영종)', '동구': '중구·동구(제물포+영종)',
    '제물포구': '중구·동구(제물포+영종)', '영종구': '중구·동구(제물포+영종)',
}

TARGET_PROVINCES = [
    '강원특별자치도', '충청북도', '충청남도', 
    '전북특별자치도', '전라남도', 
    '경상북도', '경상남도', '제주특별자치도'
]

# Model 폴더 자동 생성 (없을 경우)
os.makedirs('Model', exist_ok=True)

system = platform.system()
if system == 'Windows':
    plt.rcParams['font.family'] = 'Malgun Gothic'
elif system == 'Darwin':
    plt.rcParams['font.family'] = 'AppleGothic'
else:
    plt.rcParams['font.family'] = 'NanumGothic'
plt.rcParams['axes.unicode_minus'] = False

accommodation_data = pd.read_csv(ACCOMMODATION_DATA_PATH, encoding='cp949', low_memory=False)
accommodation_data = accommodation_data[accommodation_data['영업상태명'] == '영업/정상'].copy()
accommodation_addresses = accommodation_data['도로명주소'].fillna(accommodation_data['지번주소'])

parsed_prov = []
parsed_districts = []
for a in accommodation_addresses:
    if pd.isna(a):
        parsed_prov.append(None)
        parsed_districts.append(None)
        continue
    tokens = str(a).split()
    if len(tokens) < 2:
        parsed_prov.append(None)
        parsed_districts.append(None)
        continue
    
    t0 = tokens[0]
    t1 = tokens[1]
    
    if '전남광주' in t0 or t0 == '광주특별시':
        p = '광주광역시' if t1 in GWANGJU_GU else '전라남도'
        parsed_prov.append(p)
        parsed_districts.append(t1)
        continue
        
    p = None
    for key, value in PROV_MAP.items():
        if key in t0:
            p = value
            break
            
    if p is None:
        parsed_prov.append(None)
        parsed_districts.append(None)
        continue
        
    if p == '세종특별자치시':
        parsed_prov.append(p)
        parsed_districts.append('세종시')
    else:
        parsed_prov.append(p)
        parsed_districts.append(t1)

accommodation_data['province'] = parsed_prov
accommodation_data['sigungu'] = parsed_districts
accommodation_data = accommodation_data.dropna(subset=['province', 'sigungu'])

unified_districts = []
for p, g in zip(accommodation_data['province'], accommodation_data['sigungu']):
    if p == '인천광역시':
        unified_districts.append(INCHEON_MERGE.get(g, g))
    else:
        unified_districts.append(g)
accommodation_data['sigungu'] = unified_districts

accommodation_by_district = accommodation_data.groupby(['province', 'sigungu']).size().reset_index(name='accommodation_count')

population_data = pd.read_csv(POPULATION_DATA_PATH, encoding='utf-8')
population_data = population_data[population_data['year'] == TARGET_YEAR].copy()

population_districts = []
for idx, row in population_data.iterrows():
    p = row['province']
    if p == '세종특별자치시':
        population_districts.append('세종시')
    else:
        reg = str(row['region'])
        g = reg.split()[0]
        if p == '인천광역시':
            population_districts.append(INCHEON_MERGE.get(g, g))
        else:
        	population_districts.append(g)
population_data['sigungu'] = population_districts

population_by_district = population_data.groupby(['province', 'sigungu'])['population'].sum().reset_index()

analysis_data = population_by_district.merge(accommodation_by_district, on=['province', 'sigungu'], how='left')
analysis_data = analysis_data[analysis_data['province'].isin(TARGET_PROVINCES)].copy()
analysis_data['accommodation_count'] = analysis_data['accommodation_count'].fillna(0)

print(f'분석 대상 시/군/구: {len(analysis_data)}개\n')

population_features = analysis_data[['population']].values
accommodation_targets = analysis_data['accommodation_count'].values

regression_model = LinearRegression()
regression_model.fit(population_features, accommodation_targets)
analysis_data['predicted'] = regression_model.predict(population_features)

analysis_data['vulnerability_gap'] = analysis_data['predicted'] - analysis_data['accommodation_count']

vulnerability_ranking = analysis_data.sort_values('vulnerability_gap', ascending=False)
vulnerability_ranking.to_csv('Model/vulnerability_result.csv', index=False, encoding='utf-8-sig')

fig, axes = plt.subplots(1, 2, figsize=(16, 7))

sns.scatterplot(data=analysis_data, x='population', y='accommodation_count', ax=axes[0], color='royalblue', s=70)
axes[0].plot(population_features, analysis_data['predicted'], color='red', linestyle='--', label='LinearRegression 예측선')
axes[0].set_title('인구 수 대비 숙박업소 예측')
axes[0].set_xlabel('인구 (2025)')
axes[0].set_ylabel('숙박업소 수')
axes[0].legend()

top_vulnerable_districts = vulnerability_ranking.head(15).copy()
top_vulnerable_districts['label'] = top_vulnerable_districts['province'].str[:2] + ' ' + top_vulnerable_districts['sigungu']
sns.barplot(data=top_vulnerable_districts, x='vulnerability_gap', y='label', ax=axes[1], palette='crest')
axes[1].set_title('숙박 취약 지역 순차적 순위 15개')
axes[1].set_xlabel('부족한 숙박업소 수')
axes[1].set_ylabel('')

plt.tight_layout()
plt.savefig('Model/vulnerability_analysis_plot.png', dpi=150)
plt.close()

result_columns = ['province', 'sigungu', 'population', 'accommodation_count', 'predicted', 'vulnerability_gap']
print('숙소 부족 지역 순차적순위 20개')
print(vulnerability_ranking[result_columns].head(20).round(1).to_string(index=False))