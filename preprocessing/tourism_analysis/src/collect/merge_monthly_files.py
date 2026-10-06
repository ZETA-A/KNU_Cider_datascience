from pathlib import Path

import pandas as pd


def merge_monthly_files(
    monthly_data_dir: Path,
    output_path: Path,
) -> pd.DataFrame:

    files = sorted(monthly_data_dir.glob("visitor_*.csv"))

    if not files:
        raise FileNotFoundError("월별 데이터가 없습니다.")

    frames = []

    for file in files:
        print("병합:", file.name)

        df = pd.read_csv(
            file,
            dtype={
                "signguCode": str,
                "touDivCd": str,
                "daywkDivCd": str,
            },
        )

        frames.append(df)

    merged = pd.concat(frames, ignore_index=True)
    merged = merged.drop_duplicates()

    output_path.parent.mkdir(parents=True, exist_ok=True)
    merged.to_csv(
        output_path,
        index=False,
        encoding="utf-8-sig",
    )

    print()
    print("전체 원본 데이터:", merged.shape)
    print("전체 파일 저장:", output_path)

    return merged
