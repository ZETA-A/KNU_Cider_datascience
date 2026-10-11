from pathlib import Path

from collect.collect_region_codes import collect_region_codes

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DATA_DIR = BASE_DIR / "data" / "raw"


def main():
    collect_region_codes(RAW_DATA_DIR)


if __name__ == "__main__":
    main()
