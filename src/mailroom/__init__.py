import sys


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
    # Placeholder: real code comes after the checks fail.
    return False


def count_new(path, run_date):
    # Placeholder: real code comes after the checks fail.
    return 0


def first_monday(year, month):
    # Placeholder: real code comes after the checks fail.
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
