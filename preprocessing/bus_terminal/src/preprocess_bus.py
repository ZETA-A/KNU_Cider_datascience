import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from preprocess.count_terminals import count_terminals
from preprocess.save_data import save_data

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DATA_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
BUS_FILE = PROCESSED_DIR / "bus_terminal.csv"


def main():
    PROCESSED_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    result = count_terminals(RAW_DATA_DIR / "kakao_terminals_raw.csv")
    save_data(result, BUS_FILE)

    print()
    print("전처리 완료")


if __name__ == "__main__":
    main()
