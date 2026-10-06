import pandas as pd

def add_features(
    df: pd.DataFrame,
) -> pd.DataFrame:
    df = df.copy()

    df["total_tourist_count"] = (
        df["domestic_visitor_count"]
        + df["foreign_visitor_count"]
    )

    df["year"] = df["date"].dt.year
    df["month"] = df["date"].dt.month

    return df