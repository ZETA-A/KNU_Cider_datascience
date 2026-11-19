import re

import pandas as pd

COLUMNS = [
    "region_code", "province", "region", "역이름", "KTX/SRT",
    "소요시간", "소요시간_분", "역상태", "화물역표기",
]


def duration_minutes(value):
    if not re.fullmatch(r"(?:(\d+)시간\s*)?(?:(\d+)분)?", value) or not value:
        return pd.NA
    hours = re.search(r"(\d+)시간", value)
    minutes = re.search(r"(\d+)분", value)
    return (int(hours.group(1)) * 60 if hours else 0) + (int(minutes.group(1)) if minutes else 0)


def select_columns(frame):
    result = frame.copy()
    valid_flags = {"True", "False", "조회실패"}
    if not result["KTX/SRT"].isin(valid_flags).all():
        raise ValueError("확인되지 않은 KTX/SRT 분류가 있습니다.")
    result["소요시간_분"] = result["소요시간"].map(duration_minutes).astype("Int64")
    labels = result["역분류"] + " " + result["지도역명"]
    result["역상태"] = "미확인"
    result.loc[labels.str.contains("폐역"), "역상태"] = "폐역표기"
    result.loc[labels.str.contains("신호장"), "역상태"] = "신호장표기"
    result["화물역표기"] = labels.str.contains("화물").map({True: "있음", False: "미확인"})
    return result[COLUMNS].sort_values(["region_code", "역이름"], kind="stable")
