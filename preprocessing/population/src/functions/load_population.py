from pathlib import Path

import pandas as pd


def load_population(raw_dir: Path, years: tuple[int, ...]) -> pd.DataFrame:
    files = sorted(raw_dir.glob('*.csv'))
    if not files:
        raise FileNotFoundError(f'원본 CSV 없음: {raw_dir}')
    columns = [f'{year}년12월_총인구수' for year in years]
    frames = []
    for path in files:
        df = pd.read_csv(path, encoding='cp949', dtype=str, keep_default_na=False)
        required = ['행정구역', *columns]
        if missing := set(required) - set(df.columns):
            raise ValueError(f'{path.name}: 필수 열 누락 {sorted(missing)}')
        frames.append(df[required])
    df = pd.concat(frames, ignore_index=True)
    df = df.melt(id_vars='행정구역', var_name='year', value_name='population')
    df['year'] = df.year.str[:4].astype(int)
    values = df.population.str.replace(',', '', regex=False).str.strip()
    if not values.str.fullmatch(r'[0-9]+').all():
        raise ValueError('총인구에 결측값 또는 정수가 아닌 값이 있습니다.')
    df['population'] = values.astype('int64')
    print(f'[LOAD] 원본 {len(files)}개, 연말 인구 {len(df)}행')
    return df
