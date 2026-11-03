from datetime import datetime
from pathlib import Path

import pandas as pd


def save_data(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix('.tmp')
    df.to_csv(temporary, index=False, encoding='utf-8-sig')
    if path.exists():
        archive = path.parent / 'archive' / datetime.now().strftime('%Y%m%d_%H%M%S_%f')
        archive.mkdir(parents=True, exist_ok=True)
        path.rename(archive / path.name)
    temporary.replace(path)
    print(f'[SAVE] {path.name} {df.shape}')
