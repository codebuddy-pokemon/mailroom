# The checks: each email rule, and all problems with their line numbers.
from mailroom.issue import Issue


def check_subject(issue: Issue) -> list[str]:
    # Rule 1: the Subject line must be there, not empty, and 50 characters or fewer.
    lines = issue.lines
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


def check_preview(issue: Issue) -> list[str]:
    # Rule 2: the second line must be "Preview: ..." with 90 characters or fewer.
    lines = issue.lines
    if len(lines) < 2 or not lines[1].startswith("Preview:"):
        return ["preview line is missing"]
    # Skip the 8 characters of "Preview:", then trim spaces from both ends.
    preview = lines[1][8:].strip()
    if preview == "":
        return ["preview is empty"]
    if len(preview) > 90:
        return ["preview is longer than 90 characters"]
    # The preview must say something new, not repeat the subject.
    # Only an exact repeat (capitals ignored) can be caught here; a reworded one needs a person.
    if preview.lower() == issue.subject.lower():
        return ["preview repeats the subject"]
    return []


def check_greeting(issue: Issue) -> list[str]:
    # Rule 3: greet the reader with {{first_name}}.
    # The greeting line is the first line that starts with "Hi".
    # The name must be on that line, not somewhere else in the issue.
    for line in issue.lines:
        if line.startswith("Hi"):
            if "{{first_name}}" in line:
                return []
            return ["greeting has no {{first_name}}"]
    # The loop finished without finding a "Hi" line.
    return ["greeting has no {{first_name}}"]


def check_link(issue: Issue) -> list[str]:
    # Rule 4: exactly one link written as [Button text](https://...).
    # "](http" matches both https:// and http:// links.
    # {{unsubscribe_url}} is not written this way, so it does not count.
    problems = []
    if len(issue.links) != 1:
        problems = problems + ["there must be exactly one link"]
    # Step 24: every link must be https://. An http:// link is a problem of its own.
    for line in issue.lines:
        if "](http://" in line:
            problems = problems + ["the link must start with https://"]
            break
    return problems


def check_sign_off(issue: Issue) -> list[str]:
    # Rule 5: a sign-off before the footer, like "Steep well,".
    # A sign-off is a line that ends with a comma and does not start with "Hi",
    # so the greeting "Hi {{first_name}}," does not count.
    for line in issue.lines:
        if line.endswith(",") and not line.startswith("Hi"):
            return []
    return ["sign-off is missing"]


def check_footer(issue: Issue) -> list[str]:
    # Rule 5: both footer lines must be there, anywhere in the issue.
    has_reason = False
    has_unsubscribe = False
    for line in issue.lines:
        if line.startswith("You're getting this because"):
            has_reason = True
        if "Unsubscribe: {{unsubscribe_url}}" in line:
            has_unsubscribe = True
    if has_reason and has_unsubscribe:
        return []
    return ["footer is missing"]


def check_issue(issue: Issue) -> list[str]:
    # Run every rule, in order, and collect all the problems in one list.
    problems = []
    problems = problems + check_subject(issue)
    problems = problems + check_preview(issue)
    problems = problems + check_greeting(issue)
    problems = problems + check_link(issue)
    problems = problems + check_sign_off(issue)
    problems = problems + check_footer(issue)
    return problems


def line_number_for(problem: str, issue: Issue) -> int:
    # Find the line a problem points at. 0 means there is no line to point to,
    # because the thing is missing.
    subject_problems = ["subject is empty", "subject is longer than 50 characters", "subject is not the first line"]
    number = 0
    links_seen = 0
    for line in issue.lines:
        number = number + 1
        if problem in subject_problems and line.startswith("Subject:"):
            return number
        if problem == "preview is longer than 90 characters" and number == 2:
            return number
        if problem == "the link must start with https://" and "](http://" in line:
            return number
        if problem == "there must be exactly one link":
            links_seen = links_seen + line.count("](http")
            # The second link is the extra one.
            if links_seen >= 2:
                return number
    return 0


def check_issue_with_lines(issue: Issue) -> list[str]:
    # The same problems as check_issue, with "line N: " in front when there is a line.
    result = []
    for problem in check_issue(issue):
        number = line_number_for(problem, issue)
        if number == 0:
            result = result + [problem]
        else:
            result = result + ["line " + str(number) + ": " + problem]
    return result
