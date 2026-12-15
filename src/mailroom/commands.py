# The commands: the only module that prints.
import sys

from mailroom.subscribers import read_subscribers, import_subscribers, count_subscribers, count_in_group
from mailroom.issue import read_issue
from mailroom.checks import check_issue_with_lines


def main() -> None:
    path = "data/subscribers.csv"
    words = sys.argv[1:]
    if words == ["subscribers"]:
        subscribers = read_subscribers(path)
        print("Total:", count_subscribers(subscribers))
        for group in ["tea-curious", "gift-buyers", "daily-drinkers"]:
            print(group + ":", count_in_group(subscribers, group))
    elif len(words) == 2 and words[0] == "check":
        issue = read_issue(words[1])
        problems = check_issue_with_lines(issue)
        if problems == []:
            print("OK")
        else:
            for problem in problems:
                print(problem)
            # Exit code 1 tells the shell the check failed.
            sys.exit(1)
    elif len(words) == 2 and words[0] == "import":
        accepted, rejected = import_subscribers(words[1])
        for subscriber in accepted:
            print("accepted:", subscriber.full_name)
        for row in rejected:
            print("rejected:", row.first_name, row.last_name, "-", row.reason)
    else:
        print("Usage: uv run mailroom subscribers")
        print("       uv run mailroom check <issue file>")
        print("       uv run mailroom import <csv file>")
