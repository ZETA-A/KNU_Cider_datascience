from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import pandas as pd

def preserve_file(path: Path) -> None:
    if path.exists():
        stamp = datetime.now(ZoneInfo("Asia/Seoul")).strftime("%Y%m%dT%H%M%S%f")
        archive_dir = path.parent / "archive" / stamp
        archive_dir.mkdir(parents=True, exist_ok=False)
        path.rename(archive_dir / path.name)


def save_data(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    preserve_file(path)

    df.to_csv(
        path,
        index=False,
        encoding="utf-8-sig",
    )

    print(f"[SAVE] {path.name} {df.shape}")
