from pathlib import Path

from collect.collect_month import collect_month
from collect.save_monthly_data import save_monthly_data


def collect_all(
    start_year: int,
    end_year: int,
    monthly_data_dir: Path,
    service_key: str,
    url: str,
    num_of_rows: int,
) -> None:

    for year in range(start_year, end_year + 1):
        for month in range(1, 13):
            file_path = (
                monthly_data_dir
                / f"visitor_{year}_{month:02d}.csv"
            )

            if file_path.exists():
                print(f"{year}-{month:02d} 이미 존재 → 건너뜀")
                continue

            try:
                df = collect_month(
                    year,
                    month,
                    service_key,
                    url,
                    num_of_rows,
                )

                save_monthly_data(df, file_path)

            except Exception as error:
                print()
                print(f"{year}-{month:02d} 수집 실패")
                raise RuntimeError(f"{year}-{month:02d} 수집을 완료하지 못했습니다.") from None
