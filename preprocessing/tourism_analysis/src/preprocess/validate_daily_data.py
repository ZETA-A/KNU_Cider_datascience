import numpy as np
import pandas as pd

from preprocess.columns import VISITOR_COLUMNS

def validate_daily_data(
    df: pd.DataFrame,
) -> None:
    if df.empty:
        raise ValueError("전처리 결과가 비어 있습니다.")

    counts = df[VISITOR_COLUMNS]

    if not np.isfinite(counts.to_numpy()).all() or counts.lt(0).any().any():
        raise ValueError("방문객 수에 결측치, 잘못된 숫자 또는 음수가 존재합니다.")

    duplicate_count = df.duplicated(
        subset=[
            "date",
            "region_code",
        ]
    ).sum()

    if duplicate_count:
        raise ValueError(
            f"날짜 + 지역 기준 중복 데이터가 "
            f"{duplicate_count}개 존재합니다."
        )

    if df["date"].isna().any():
        raise ValueError(
            "날짜에 결측치가 존재합니다."
        )

    if df["region_code"].isna().any():
        raise ValueError(
            "지역 코드에 결측치가 존재합니다."
        )

    print("[VALID] 중복 데이터 없음")
    print(
        f"[VALID] 지역 수: "
        f"{df['region_code'].nunique()}"
    )
    print(
        f"[VALID] 날짜 수: "
        f"{df['date'].nunique()}"
    )
