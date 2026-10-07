from datetime import datetime
from pathlib import Path

import pandas as pd


def preserve_existing(paths, raw_dir: Path):
    existing = [path for path in paths if path.exists()]
    if existing:
        archive = raw_dir / "archive" / datetime.now().strftime("%Y%m%dT%H%M%S%f")
        archive.mkdir(parents=True, exist_ok=True)
        for path in existing:
            path.replace(archive / path.name)


def save_data(df: pd.DataFrame, path: Path, raw_dir: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    df.to_csv(temporary, index=False, encoding="utf-8-sig")
    preserve_existing([path], raw_dir)
    temporary.replace(path)
    print(f"[SAVE] {path.name} {df.shape}")
