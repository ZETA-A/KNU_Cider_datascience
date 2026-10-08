import pandas as pd
from pathlib import Path

raw_folder = Path("preprocessing/coastal/data/raw")

file_path = list(raw_folder.glob("*.csv"))[0]

df = pd.read_csv(file_path, encoding="cp949")

print(df.head())
print(df.columns)
print("데이터 개수:", len(df))