from datetime import datetime
from pathlib import Path

import pandas as pd


def save_data(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    df.to_csv(temporary, index=False, encoding="utf-8-sig")
    if path.exists():
        data_dir = path.parent.parent
        raw_dir = path.parent if path.parent.name == "raw" else data_dir / "raw"
        archive = raw_dir / "archive" / datetime.now().strftime("%Y%m%dT%H%M%S%f")
        archive.mkdir(parents=True, exist_ok=True)
        path.replace(archive / path.name)
    temporary.replace(path)
    print(f"[SAVE] {path.name} {df.shape}")


def save_reports(df: pd.DataFrame, duplicates: pd.DataFrame, raw_data_dir: Path) -> None:
    candidates = df.duplicated(["year", "source_province", "source_region", "festival_name"], keep=False)
    reports = {
        "festival_region_matches.csv": df,
        "unmatched_regions.csv": df.loc[df["region_code"].eq("")],
        "duplicate_records.csv": duplicates,
        "duplicate_candidates.csv": df.loc[candidates],
    }
    for name, data in reports.items():
        save_data(data, raw_data_dir / name)
