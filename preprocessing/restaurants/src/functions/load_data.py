from pathlib import Path
import pandas as pd

COLUMNS = ['관리번호', '개방자치단체코드', '인허가일자', '폐업일자', '영업상태명', '업태구분명', '도로명주소', '지번주소']


def load_data(path: Path, issue_file: Path) -> pd.DataFrame:
    df = pd.read_csv(path, encoding='cp949', usecols=COLUMNS, dtype=str, keep_default_na=False)
    if df['관리번호'].eq('').any() or df['관리번호'].duplicated().any():
        raise ValueError('관리번호 누락·중복')
    df['permit_date'] = pd.to_datetime(df['인허가일자'], format='%Y-%m-%d', errors='coerce')
    df['closure_date'] = pd.to_datetime(df['폐업일자'], format='%Y-%m-%d', errors='coerce')
    if (df['폐업일자'].ne('') & df.closure_date.isna()).any() or (df.closure_date < df.permit_date).any():
        raise ValueError('폐업 날짜 오류')
    invalid = df.permit_date.isna()
    unknown = df['영업상태명'].eq('폐업') & df.closure_date.isna()
    if not df['영업상태명'].isin(['폐업', '영업/정상']).all():
        raise ValueError('새로운 영업 상태: 해석 필요')
    issues = df.loc[invalid | unknown, COLUMNS].copy()
    issues['reason'] = ['invalid_permit_date' if bad else 'missing_closure_date' for bad in invalid[invalid | unknown]]
    issues.to_csv(issue_file, index=False, encoding='utf-8-sig')
    df.attrs['types'] = sorted(df['업태구분명'].unique())
    print(f'[LOAD] {len(df):,}건; 인허가일 오류 {invalid.sum()}건, 폐업일 미상 {unknown.sum()}건')
    return df.loc[~invalid & df.permit_date.le('2025-12-31') & (df.closure_date.ge('2022-01-01') | df.closure_date.isna())].copy()
