# The commands: the only module that prints.
import sys

from mailroom.subscribers import count_subscribers, count_in_group
from mailroom.issue import read_issue
from mailroom.checks import check_issue_with_lines


def main() -> None:
    path = "data/subscribers.csv"
    words = sys.argv[1:]
    if words == ["subscribers"]:
        print("Total:", count_subscribers(path))
        for group in ["tea-curious", "gift-buyers", "daily-drinkers"]:
            print(group + ":", count_in_group(path, group))
    elif len(words) == 2 and words[0] == "check":
        issue_text = read_issue(words[1])
        problems = check_issue_with_lines(issue_text)
        if problems == []:
            print("OK")
        else:
            for problem in problems:
                print(problem)
            # Exit code 1 tells the shell the check failed.
            sys.exit(1)
    else:
        print("Usage: uv run mailroom subscribers")
        print("       uv run mailroom check <issue file>")
