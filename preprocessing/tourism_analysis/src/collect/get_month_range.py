import calendar
from datetime import datetime

def get_month_range(year, month):

    start_date = datetime(
        year,
        month,
        1
    )

    last_day = calendar.monthrange(
        year,
        month
    )[1]

    end_date = datetime(
        year,
        month,
        last_day
    )

    return (
        start_date.strftime("%Y%m%d"),
        end_date.strftime("%Y%m%d")
    )
