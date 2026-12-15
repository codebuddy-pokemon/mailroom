# The commands: the only module that prints.
# Exit codes: 0 all fine, 1 problems found (all printed), 2 stopped (no file, wrong columns).
import asyncio
import os
import sys
import time
from pathlib import Path

from pydantic import ValidationError

from mailroom.subscribers import Rejected, WrongColumnsError, import_subscribers, import_with_our_rules, count_subscribers, count_in_group, COLUMNS
from mailroom.issue import read_issue
from mailroom.send_date import BadRunDate, read_run_date
from mailroom.checks import check_issue_with_lines
from mailroom.report import SentLog, write_sent, read_sent, group_counts, failures
from mailroom.plan import write_plan, read_plan, check_plan, fill_text, build_plan
from mailroom.guard import guard
from mailroom.sending import SendRefused, SendFailed, send_email, get_email, send_one_by_one, send_at_once, idempotency_key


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
    except MissingSubscribersFile as error:
        print("Stopped: " + str(error) + ".")
        sys.exit(2)
    except BadRunDate as error:
        print("Stopped: " + str(error) + ".")
        sys.exit(2)
    except SendRefused as error:
        print("Stopped: " + str(error) + ". Nothing was sent.")
        sys.exit(2)
    except SendFailed as error:
        message = str(error)
        if not message.endswith("?"):
            message = message + "."
        print("Stopped: " + message)
        sys.exit(2)


def print_problems(rejected: list[Rejected]) -> None:
    for problem in rejected:
        print("row " + str(problem.row) + ": " + problem.first_name + " " + problem.last_name + " - " + problem.reason)


def log_retry(try_number: int, wait: float) -> None:
    print("try " + str(try_number) + " failed, waiting " + str(wait) + " seconds")


class MissingSubscribersFile(Exception):
    pass


def take_subscribers_option(words: list[str]) -> tuple[str, list[str]]:
    # "--subscribers <csv file>" picks another subscriber list, like the studio's.
    # Gives back the file and the words without the option.
    if "--subscribers" not in words:
        return "data/subscribers.csv", words
    place = words.index("--subscribers")
    if place + 1 >= len(words):
        raise MissingSubscribersFile("--subscribers needs a csv file after it")
    return words[place + 1], words[:place] + words[place + 2:]


def run(words: list[str]) -> None:
    path, words = take_subscribers_option(words)
    if words == ["guard"]:
        # A Claude Code hook pipes its tool call in. Exit 2 blocks the call,
        # and what we print to standard error goes back to Claude.
        reason = guard(sys.stdin.read())
        if reason != "":
            print("Mailroom guard: " + reason + ".", file=sys.stderr)
            sys.exit(2)
        sys.exit(0)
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
            accepted, rejected = import_with_our_rules(words[1], read_run_date(words[3]))
        else:
            accepted, rejected = import_with_our_rules(words[1], None)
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
            accepted, rejected = import_with_our_rules(words[1], read_run_date(words[3]))
        else:
            # Without a run date: the model, then the @example.com rule (no date rule).
            accepted, rejected = import_with_our_rules(words[1], None)
        for subscriber in accepted:
            print("accepted:", subscriber.full_name)
        if rejected != []:
            print_problems(rejected)
            sys.exit(1)
    elif len(words) == 5 and words[0] == "send" and words[2] == "--dry-run" and words[3] == "--run-date":
        # A dry run: check the issue, then write what would go out. Nothing is sent.
        issue = read_issue(words[1])
        subscribers, rejected = import_subscribers(path)
        if rejected != []:
            print_problems(rejected)
            sys.exit(1)
        os.makedirs("outbox", exist_ok=True)
        problems = write_plan(issue, subscribers, read_run_date(words[4]), "outbox/plan.json")
        if problems != []:
            for problem in problems:
                print(problem)
            print("No plan written.")
            sys.exit(1)
        print("Plan written to outbox/plan.json: " + str(len(subscribers)) + " emails. Nothing was sent.")
    elif len(words) in [6, 8] and words[0] == "send" and words[2] == "--run-date" and words[4] == "--latency":
        # Send the whole plan to the practice server, one by one or --at-once N, and time it.
        issue = read_issue(words[1])
        problems = check_issue_with_lines(issue)
        if problems != []:
            for problem in problems:
                print(problem)
            print("Nothing was sent.")
            sys.exit(1)
        subscribers, rejected = import_subscribers(path)
        if rejected != []:
            print_problems(rejected)
            sys.exit(1)
        plan = build_plan(issue, subscribers, read_run_date(words[3]))
        emails = []
        for entry in plan.entries:
            emails = emails + [(entry.to, entry.subject, entry.text)]
        latency = float(words[5])
        start = time.perf_counter()
        if len(words) == 8 and words[6] == "--at-once":
            results = asyncio.run(send_at_once(emails, latency, int(words[7]), Path(words[1]).stem))
            how = "at most " + words[7] + " at once"
        else:
            results = send_one_by_one(emails, latency, Path(words[1]).stem)
            how = "one by one"
        seconds = time.perf_counter() - start
        # Write what happened to every email, for `mailroom report`.
        os.makedirs("outbox", exist_ok=True)
        write_sent(SentLog(records=results), "outbox/sent.json")
        print("Sent " + str(len(results) - len(failures(SentLog(records=results)))) + " of " + str(len(results)) + " emails " + how + " in " + str(round(seconds, 1)) + " seconds.")
        print("What happened to each email is in outbox/sent.json. See it with: uv run mailroom report")
        if failures(SentLog(records=results)) != []:
            sys.exit(1)
    elif len(words) == 3 and words[0] == "send" and words[1] == "--from-plan":
        # Read the plan back through the model and check it again. Nothing is sent yet.
        try:
            plan = read_plan(words[2])
        except ValidationError as error:
            print("Stopped: " + words[2] + " is not a valid plan (" + str(error.error_count()) + " problems).")
            sys.exit(2)
        problems = check_plan(plan)
        if problems != []:
            for problem in problems:
                print(problem)
            sys.exit(1)
        print("Plan OK: " + words[2])
    elif len(words) == 4 and words[0] == "send-one" and words[2] == "--to":
        # Send one email to the practice server. The check runs first.
        issue = read_issue(words[1])
        problems = check_issue_with_lines(issue)
        if problems != []:
            for problem in problems:
                print(problem)
            print("Nothing was sent.")
            sys.exit(1)
        # One practice email has no subscriber behind it, so the greeting says "Hi there,".
        key = idempotency_key(Path(words[1]).stem, words[3])
        status_code, email_id = send_email(words[3], issue.subject, fill_text(issue, "there"), key, log_retry)
        print("Status code:", status_code)
        print("Id:", email_id)
        email = get_email(email_id)
        print("Status:", email["status"])
        print("Created:", email["created_at"])
    elif len(words) == 2 and words[0] == "email":
        # Fetch one email back from the practice server by its id.
        email = get_email(words[1])
        print("Status:", email["status"])
        print("Created:", email["created_at"])
    elif words == ["report"]:
        # How many each group got, and any failures, from the last send.
        log = read_sent("outbox/sent.json")
        subscribers, rejected = import_subscribers(path)
        for group, count in group_counts(log, subscribers).items():
            print(group + ":", count)
        problems = failures(log)
        if problems == []:
            print("No failures.")
        else:
            print("Failures:")
            for record in problems:
                print("  " + record.to + " - " + record.status)
            sys.exit(1)
    else:
        print("Usage: uv run mailroom subscribers")
        print("       uv run mailroom check <issue file>")
        print("       uv run mailroom import <csv file> [--run-date YYYY-MM-DD] [--strict]")
        print("       uv run mailroom send <issue file> --dry-run --run-date YYYY-MM-DD")
        print("       uv run mailroom send --from-plan outbox/plan.json")
        print("       uv run mailroom send <issue file> --run-date YYYY-MM-DD --latency 0.3 [--at-once 5]")
        print("       uv run mailroom send-one <issue file> --to delivered@resend.dev")
        print("       uv run mailroom email <id>")
        print("       uv run mailroom report")
        print("       uv run mailroom guard   (reads a Claude Code hook's tool call on standard input)")
        print("Add --subscribers <csv file> to subscribers, send or report to use another list.")
