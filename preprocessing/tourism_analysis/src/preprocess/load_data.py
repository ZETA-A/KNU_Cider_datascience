from pathlib import Path
import pandas as pd

def load_data(path: Path) -> pd.DataFrame:

    df = pd.read_csv(
        path,
        dtype={
            "signguCode": str,
            "touDivCd": str,
            "daywkDivCd": str,
        },
    )

    print(f"[LOAD] 원본 데이터: {df.shape}")

    return df