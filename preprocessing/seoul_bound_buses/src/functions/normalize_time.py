from datetime import datetime, timedelta
import re


def normalize_time(value):
    text = str(value)
    if not re.fullmatch(r'\d{12}|\d{14}', text):
        raise ValueError('지원하지 않는 배차 시각 형식')
    date = datetime.strptime(text[:8], '%Y%m%d')
    hour, minute = int(text[8:10]), int(text[10:12])
    second = int(text[12:14]) if len(text) == 14 else 0
    if hour > 24 or minute > 59 or second > 59:
        raise ValueError('배차 시각 범위 오류')
    return (date + timedelta(hours=hour, minutes=minute, seconds=second)).isoformat()
