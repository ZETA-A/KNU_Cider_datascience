from pathlib import Path

from preprocess.station_addresses import save_with_addresses

RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"
RAW_PATH = RAW_DIR / "station_rail_raw.csv"
ADDRESS_PATH = RAW_DIR / "station_addresses.csv"


def main():
    result = save_with_addresses(RAW_PATH, ADDRESS_PATH)
    print(f"주소·시군구 연결: {len(result)}개 역")
    print(f"저장: {RAW_PATH}")


if __name__ == "__main__":
    main()
