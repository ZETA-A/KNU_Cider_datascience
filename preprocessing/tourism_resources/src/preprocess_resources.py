from pathlib import Path

import pandas as pd

from preprocess.load_data import load_data
from preprocess.clean_data import clean_data
from preprocess.classify_resources import classify_resources
from preprocess.regions import build_region_crosswalk, match_regions
from preprocess.validate_resource_data import validate_resource_data
from preprocess.aggregate import aggregate_resources
from preprocess.save_data import save_data

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DATA_DIR = BASE_DIR / "data" / "raw"
RAW_FILE = RAW_DATA_DIR / "tourism_resource_raw.csv"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
RESOURCE_FILE = PROCESSED_DIR / "tourism_resource_counts.csv"


def main():
    PROCESSED_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    df = load_data(RAW_FILE)
    collected_at = df.attrs["collected_at"]
    df, duplicates = clean_data(df)
    classification = pd.read_csv(
        RAW_DATA_DIR / "analysis_classification.csv",
        dtype=str,
        keep_default_na=False,
    )
    codes = pd.read_csv(
        RAW_DATA_DIR / "region_codes.csv",
        dtype=str,
        keep_default_na=False,
    )

    df = classify_resources(df, classification)
    crosswalk, regions = build_region_crosswalk(codes)
    df = match_regions(df, crosswalk)

    save_data(duplicates, PROCESSED_DIR / "duplicate_contentids.csv")
    save_data(crosswalk, PROCESSED_DIR / "region_crosswalk.csv")
    save_data(df.loc[df["analysis_type"].eq("unclassified")], PROCESSED_DIR / "unclassified.csv")
    save_data(df.loc[df["analysis_type"].eq("excluded")], PROCESSED_DIR / "excluded.csv")
    save_data(
        df.loc[df["region_code"].isna() | df["region_code"].eq("")],
        PROCESSED_DIR / "unmatched_regions.csv",
    )

    save_data(
        df.loc[df["region_link_method"].eq("exact_address_code_table")],
        PROCESSED_DIR / "recovered_regions.csv",
    )

    validate_resource_data(df, PROCESSED_DIR / "validation.json", collected_at)
    resource_df = aggregate_resources(df, regions, collected_at)
    save_data(resource_df, RESOURCE_FILE)

    print()
    print("전처리 완료")


if __name__ == "__main__":
    main()
