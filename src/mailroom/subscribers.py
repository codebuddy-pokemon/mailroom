# Subscribers and dates: reading the list, counting, and who is new.
from datetime import date


def count_subscribers(path: str) -> int:
    with open(path) as file:
        lines = file.read().splitlines()
    # The first line is the header, not a subscriber.
    return len(lines) - 1


def count_in_group(path: str, group: str) -> int:
    with open(path) as file:
        lines = file.read().splitlines()
    count = 0
    for line in lines[1:]:
        parts = line.split(",")
        # Column 3 (counting from 0) is the group.
        if parts[3] == group:
            count = count + 1
    return count


def is_new(joined_on: date, run_date: date) -> bool:
    # New means joined 0 to 30 days before the run date. Day 30 is included.
    gap = run_date - joined_on
    return 0 <= gap.days <= 30


def count_new(path: str, run_date: date) -> int:
    with open(path) as file:
        lines = file.read().splitlines()
    count = 0
    for line in lines[1:]:
        parts = line.split(",")
        # Column 4 (counting from 0) is joined_on, written like 2026-10-21.
        joined_on = date.fromisoformat(parts[4])
        if is_new(joined_on, run_date):
            count = count + 1
    return count
