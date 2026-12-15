# The commands: the only module that prints.
# Exit codes: 0 all fine, 1 problems found (all printed), 2 stopped (no file, wrong columns).
import sys
from datetime import date

from mailroom.subscribers import Rejected, WrongColumnsError, import_subscribers, import_with_our_rules, count_subscribers, count_in_group, COLUMNS
from mailroom.issue import read_issue
from mailroom.checks import check_issue_with_lines


def main() -> None:
    # A user's mistake gets one plain sentence and exit code 2, never a traceback.
    try:
        run(sys.argv[1:])
    except FileNotFoundError as error:
        print("Stopped: there is no file called " + str(error.filename) + ".")
        sys.exit(2)
    except WrongColumnsError as error:
        print("Stopped: the first line of " + str(error) + " must be exactly: " + COLUMNS)
        sys.exit(2)


def print_problems(rejected: list[Rejected]) -> None:
    for problem in rejected:
        print("row " + str(problem.row) + ": " + problem.first_name + " " + problem.last_name + " - " + problem.reason)


def run(words: list[str]) -> None:
    path = "data/subscribers.csv"
    if words == ["subscribers"]:
        subscribers, rejected = import_subscribers(path)
        print("Total:", count_subscribers(subscribers))
        for group in ["tea-curious", "gift-buyers", "daily-drinkers"]:
            print(group + ":", count_in_group(subscribers, group))
        if rejected != []:
            print_problems(rejected)
            sys.exit(1)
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
    elif words[:1] == ["import"] and "--strict" in words:
        # --strict: stop at the first problem, by row.
        words.remove("--strict")
        if len(words) == 4 and words[2] == "--run-date":
            accepted, rejected = import_with_our_rules(words[1], date.fromisoformat(words[3]))
        else:
            accepted, rejected = import_subscribers(words[1])
        if rejected != []:
            first = rejected[0]
            for problem in rejected:
                if problem.row < first.row:
                    first = problem
            print_problems([first])
            sys.exit(1)
        for subscriber in accepted:
            print("accepted:", subscriber.full_name)
    elif words[:1] == ["import"] and len(words) in [2, 4]:
        if len(words) == 4 and words[2] == "--run-date":
            # With a run date: the model, then our own rules.
            accepted, rejected = import_with_our_rules(words[1], date.fromisoformat(words[3]))
        else:
            # Without a run date: the model only.
            accepted, rejected = import_subscribers(words[1])
        for subscriber in accepted:
            print("accepted:", subscriber.full_name)
        if rejected != []:
            print_problems(rejected)
            sys.exit(1)
    else:
        print("Usage: uv run mailroom subscribers")
        print("       uv run mailroom check <issue file>")
        print("       uv run mailroom import <csv file> [--run-date YYYY-MM-DD] [--strict]")
