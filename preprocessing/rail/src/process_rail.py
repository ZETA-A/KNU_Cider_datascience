from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_PATH = BASE_DIR / "data" / "raw" / "station_rail_raw.csv"
PROCESS_DIR = BASE_DIR / "data" / "process"
OUT_PATH = PROCESS_DIR / "station_classification.csv"

COLS = ["지역", "지역코드", "역이름", "KTX/SRT", "소요시간"]


def main():
    if not RAW_PATH.exists():
        raise FileNotFoundError(f"원본 파일이 없습니다: {RAW_PATH}")
    PROCESS_DIR.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(RAW_PATH, dtype=str).fillna("")

    ktx = df[df["KTX/SRT"] == "True"]
    normal = df[df["KTX/SRT"] == "False"]
    out = pd.concat([ktx, normal])[COLS]

    with open(OUT_PATH, "w", encoding="utf-8-sig", newline="") as f:
        f.write(f"전체 역: {len(df)}개\n")
        f.write(f"KTX/SRT 역(True): {len(ktx)}개\n")
        f.write(f"일반철도 역(False): {len(normal)}개\n")
        out.to_csv(f, index=False, lineterminator="\n")

    print(f"전체 {len(df)}개 / KTX/SRT {len(ktx)}개 / 일반철도 {len(normal)}개")
    print(f"저장: {OUT_PATH}")


if __name__ == "__main__":
    main()