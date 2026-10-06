from pathlib import Path

from preprocess.load_data import load_data
from preprocess.clean_data import clean_data
from preprocess.pivot_visitor_types import pivot_visitor_types
from preprocess.remove_general_districts import remove_general_districts
from preprocess.add_features import add_features
from preprocess.aggregate import aggregate_monthly, aggregate_annual
from preprocess.validate_daily_data import validate_daily_data
from preprocess.save_data import save_data
from preprocess.columns import VISITOR_COLUMNS

BASE_DIR = Path(__file__).resolve().parent.parent

RAW_FILE = (
    BASE_DIR
    / "data"
    / "raw"
    / "visitor_raw_2023_2025.csv"
)

PROCESSED_DIR = BASE_DIR / "data" / "processed"

DAILY_FILE = PROCESSED_DIR / "visitor_daily_2023_2025.csv"
MONTHLY_FILE = PROCESSED_DIR / "visitor_monthly_2023_2025.csv"
ANNUAL_FILE = PROCESSED_DIR / "visitor_annual_2023_2025.csv"



def main():
    PROCESSED_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    df = load_data(RAW_FILE)

    df = clean_data(df)
    df = pivot_visitor_types(df)
    df = remove_general_districts(df)
    df = add_features(df)

    validate_daily_data(df)

    daily_df = df[
        [
            "date",
            "year",
            "month",
            "region_code",
            "region",
            "day_of_week",
            *VISITOR_COLUMNS,
        ]
    ].copy()

    monthly_df = aggregate_monthly(daily_df)
    annual_df = aggregate_annual(daily_df)

    save_data(
        daily_df,
        DAILY_FILE,
    )

    save_data(
        monthly_df,
        MONTHLY_FILE,
    )

    save_data(
        annual_df,
        ANNUAL_FILE,
    )

    print()
    print("전처리 완료")


if __name__ == "__main__":
    main()
