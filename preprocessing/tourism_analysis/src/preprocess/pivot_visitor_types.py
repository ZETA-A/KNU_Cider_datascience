import pandas as pd

def pivot_visitor_types(df: pd.DataFrame) -> pd.DataFrame:
    result = (
        df.pivot_table(
            index=[
                "baseYmd",
                "signguCode",
                "signguNm",
                "daywkDivNm",
            ],
            columns="touDivCd",
            values="touNum",
            aggfunc="sum",
        )
        .reset_index()
        .rename(
            columns={
                "baseYmd": "date",
                "signguCode": "region_code",
                "signguNm": "region",
                "daywkDivNm": "day_of_week",
                "1": "local_visitor_count",
                "2": "domestic_visitor_count",
                "3": "foreign_visitor_count",
            }
        )
    )

    required_columns = [
        "local_visitor_count",
        "domestic_visitor_count",
        "foreign_visitor_count",
    ]

    missing_columns = sorted(set(required_columns) - set(result.columns))

    if missing_columns:
        raise ValueError(f"방문객 유형이 누락되었습니다: {missing_columns}")

    if result[required_columns].isna().any().any():
        raise ValueError("일부 날짜와 지역의 방문객 유형 데이터가 누락되었습니다.")

    result.columns.name = None

    return result
