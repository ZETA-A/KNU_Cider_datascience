import unicodedata
from pathlib import Path

import pandas as pd


def load_data(path: Path) -> pd.DataFrame:
    if not path.exists():
        candidates = [p for p in path.parent.glob("*.csv") if unicodedata.normalize("NFC", p.name) == path.name]
        if len(candidates) != 1:
            raise FileNotFoundError(path)
        path = candidates[0]
    columns = [
        "개방자치단체코드", "관리번호", "인허가일자", "폐업일자", "영업상태명",
        "사업장명", "업태구분명", "도로명주소", "지번주소",
    ]
    df = pd.read_csv(path, encoding="cp949", dtype=str, keep_default_na=False, usecols=columns)
    df["source_row"] = range(2, len(df) + 2)
    print(f"[LOAD] {path.name} {df.shape}")
    return df
