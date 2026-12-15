# The send date: which day an issue goes out.
from datetime import date, timedelta


def first_monday(year: int, month: int) -> date:
    # Start on the 1st and step forward one day until we reach a Monday (0).
    day = date(year, month, 1)
    while day.weekday() != 0:
        day = day + timedelta(days=1)
    return day


class BadRunDate(Exception):
    # The run date the user typed is not a real date.
    pass


def read_run_date(text: str) -> date:
    # Turn "2026-11-20" into a date, or say plainly that it is not one.
    try:
        return date.fromisoformat(text)
    except ValueError:
        raise BadRunDate("run date " + text + " is not a real date")
