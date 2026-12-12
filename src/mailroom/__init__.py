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


def main() -> None:
    print("Hello from mailroom!")
