from calendar import monthrange
from datetime import datetime
import re

import pandas as pd


def date_bounds(value):
    text = str(value).strip()
    if not re.fullmatch(r'\d{8}', text):
        return pd.NaT, pd.NaT, 'unknown'
    year, month, day = int(text[:4]), int(text[4:6]), int(text[6:])
    try:
        if month == 0 and day == 0:
            return pd.Timestamp(year, 1, 1), pd.Timestamp(year, 12, 31), 'year'
        if day == 0:
            return pd.Timestamp(year, month, 1), pd.Timestamp(year, month, monthrange(year, month)[1]), 'month'
        date = pd.Timestamp(datetime(year, month, day))
        return date, date, 'day'
    except (ValueError, OverflowError):
        return pd.NaT, pd.NaT, 'unknown'
