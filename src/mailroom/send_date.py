# The send date: which day an issue goes out.
from datetime import date, timedelta


def first_monday(year: int, month: int) -> date:
    # Start on the 1st and step forward one day until we reach a Monday (0).
    day = date(year, month, 1)
    while day.weekday() != 0:
        day = day + timedelta(days=1)
    return day
