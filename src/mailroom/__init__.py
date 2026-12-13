import sys
from datetime import date, timedelta


def count_subscribers(path):
    with open(path) as file:
        lines = file.read().splitlines()
    # The first line is the header, not a subscriber.
    return len(lines) - 1


def count_in_group(path, group):
    with open(path) as file:
        lines = file.read().splitlines()
    count = 0
    for line in lines[1:]:
        parts = line.split(",")
        # Column 3 (counting from 0) is the group.
        if parts[3] == group:
            count = count + 1
    return count


def is_new(joined_on, run_date):
    # New means joined 0 to 30 days before the run date. Day 30 is included.
    gap = run_date - joined_on
    return 0 <= gap.days <= 30


def count_new(path, run_date):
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


def first_monday(year, month):
    # Start on the 1st and step forward one day until we reach a Monday (0).
    day = date(year, month, 1)
    while day.weekday() != 0:
        day = day + timedelta(days=1)
    return day


def check_subject(issue_text):
    # Rule 1: the Subject line must be there, not empty, and 50 characters or fewer.
    lines = issue_text.splitlines()
    for line in lines:
        if line.startswith("Subject:"):
            # Rule 1 says the issue must start with the Subject line.
            if line != lines[0]:
                return ["subject is not the first line"]
            # Skip the 8 characters of "Subject:", then trim spaces from both ends.
            subject = line[8:].strip()
            if subject == "":
                return ["subject is empty"]
            if len(subject) > 50:
                return ["subject is longer than 50 characters"]
            return []
    # The loop finished without finding a Subject line.
    return ["subject line is missing"]


def check_issue(issue_text):
    # Placeholder: not written yet. Step 6 runs the tests against this first.
    return None


def main() -> None:
    path = "data/subscribers.csv"
    words = sys.argv[1:]
    if words == ["subscribers"]:
        print("Total:", count_subscribers(path))
        for group in ["tea-curious", "gift-buyers", "daily-drinkers"]:
            print(group + ":", count_in_group(path, group))
    else:
        print("Usage: uv run mailroom subscribers")
