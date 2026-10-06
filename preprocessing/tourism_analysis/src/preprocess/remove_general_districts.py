import pandas as pd

"""
    [ 본 주석은 AI 작성이 아닙니다 ]
    필요없는 일반구를 제거한다.

    예시)
    제거: 수원시 장안구, 성남시 분당구, 창원시 성산구, ....
    유지: 수원시, 종로구, 강남구, 해운대구, ....
    """

def remove_general_districts(
    df: pd.DataFrame,
) -> pd.DataFrame:
    general_gu_mask = df["region"].str.contains(
        r"시\s+.+구$",
        regex=True,
        na=False,
    )

    removed_regions = (
        df.loc[
            general_gu_mask,
            ["region_code", "region"],
        ]
        .drop_duplicates()
        .sort_values("region_code")
    )

    print(
        f"[FILTER] 일반구 제거: "
        f"{len(removed_regions)}개"
    )

    result = (
        df.loc[~general_gu_mask]
        .copy()
        .reset_index(drop=True)
    )

    print(
        f"[FILTER] 최종 지역 수: "
        f"{result['region_code'].nunique()}개"
    )

    return result

