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


def check_preview(issue_text):
    # Rule 2: the second line must be "Preview: ..." with 90 characters or fewer.
    lines = issue_text.splitlines()
    if len(lines) < 2 or not lines[1].startswith("Preview:"):
        return ["preview line is missing"]
    # Skip the 8 characters of "Preview:", then trim spaces from both ends.
    preview = lines[1][8:].strip()
    if preview == "":
        return ["preview is empty"]
    if len(preview) > 90:
        return ["preview is longer than 90 characters"]
    return []


def check_greeting(issue_text):
    # Rule 3: greet the reader with {{first_name}}.
    # The greeting line is the first line that starts with "Hi".
    # The name must be on that line, not somewhere else in the issue.
    for line in issue_text.splitlines():
        if line.startswith("Hi"):
            if "{{first_name}}" in line:
                return []
            return ["greeting has no {{first_name}}"]
    # The loop finished without finding a "Hi" line.
    return ["greeting has no {{first_name}}"]


def check_link(issue_text):
    # Rule 4: exactly one link written as [Button text](https://...).
    # "](http" matches both https:// and http:// links.
    # {{unsubscribe_url}} is not written this way, so it does not count.
    if issue_text.count("](http") == 1:
        return []
    return ["there must be exactly one link"]


def check_sign_off(issue_text):
    # Rule 5: a sign-off before the footer, like "Steep well,".
    # A sign-off is a line that ends with a comma and does not start with "Hi",
    # so the greeting "Hi {{first_name}}," does not count.
    for line in issue_text.splitlines():
        if line.endswith(",") and not line.startswith("Hi"):
            return []
    return ["sign-off is missing"]


def check_footer(issue_text):
    # Rule 5: both footer lines must be there, anywhere in the issue.
    has_reason = False
    has_unsubscribe = False
    for line in issue_text.splitlines():
        if line.startswith("You're getting this because"):
            has_reason = True
        if "Unsubscribe: {{unsubscribe_url}}" in line:
            has_unsubscribe = True
    if has_reason and has_unsubscribe:
        return []
    return ["footer is missing"]


def check_issue(issue_text):
    # Run every rule, in order, and collect all the problems in one list.
    problems = []
    problems = problems + check_subject(issue_text)
    problems = problems + check_preview(issue_text)
    problems = problems + check_greeting(issue_text)
    problems = problems + check_link(issue_text)
    problems = problems + check_sign_off(issue_text)
    problems = problems + check_footer(issue_text)
    return problems


def line_number_for(problem, issue_text):
    # Find the line a problem points at. 0 means there is no line to point to,
    # because the thing is missing.
    subject_problems = ["subject is empty", "subject is longer than 50 characters", "subject is not the first line"]
    number = 0
    links_seen = 0
    for line in issue_text.splitlines():
        number = number + 1
        if problem in subject_problems and line.startswith("Subject:"):
            return number
        if problem == "preview is longer than 90 characters" and number == 2:
            return number
        if problem == "there must be exactly one link":
            links_seen = links_seen + line.count("](http")
            # The second link is the extra one.
            if links_seen >= 2:
                return number
    return 0


def check_issue_with_lines(issue_text):
    # The same problems as check_issue, with "line N: " in front when there is a line.
    result = []
    for problem in check_issue(issue_text):
        number = line_number_for(problem, issue_text)
        if number == 0:
            result = result + [problem]
        else:
            result = result + ["line " + str(number) + ": " + problem]
    return result


def main() -> None:
    path = "data/subscribers.csv"
    words = sys.argv[1:]
    if words == ["subscribers"]:
        print("Total:", count_subscribers(path))
        for group in ["tea-curious", "gift-buyers", "daily-drinkers"]:
            print(group + ":", count_in_group(path, group))
    elif len(words) == 2 and words[0] == "check":
        with open(words[1]) as file:
            issue_text = file.read()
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
