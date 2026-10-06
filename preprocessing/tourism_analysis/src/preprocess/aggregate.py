import pandas as pd

from preprocess.columns import VISITOR_COLUMNS

def aggregate_monthly(
    df: pd.DataFrame
) -> pd.DataFrame:
    return (
        df.groupby(
            [
                "year",
                "month",
                "region_code",
                "region",
            ],
            as_index=False,
        )[VISITOR_COLUMNS]
        .sum()
    )


def aggregate_annual(
    df: pd.DataFrame,
) -> pd.DataFrame:
    return (
        df.groupby(
            [
                "year",
                "region_code",
                "region",
            ],
            as_index=False,
        )[VISITOR_COLUMNS]
        .sum()
    )
