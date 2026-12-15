# The send plan: exactly what would go out, written as JSON before anything is sent.
from datetime import date

from pydantic import BaseModel

from mailroom.checks import check_issue
from mailroom.issue import Issue
from mailroom.subscribers import Subscriber

COMPANY_ADDRESS = "12 Leaf Lane, Portland, OR 97201"
UNSUBSCRIBE_URL = "https://kettlebird.example/unsubscribe"


class Entry(BaseModel):
    # One email: who it goes to, its subject, and its text with every placeholder filled.
    to: str
    subject: str
    text: str


class Plan(BaseModel):
    # JSON has no dates, so Pydantic writes run_date as text like "2026-12-07"
    # and reads it back into a date.
    run_date: date
    entries: list[Entry]


def fill(issue: Issue, subscriber: Subscriber) -> str:
    # The issue body for one reader, with every placeholder filled.
    text = issue.body.replace("{{first_name}}", subscriber.first_name)
    text = text.replace("{{company_address}}", COMPANY_ADDRESS)
    text = text.replace("{{unsubscribe_url}}", UNSUBSCRIBE_URL)
    return text


def build_plan(issue: Issue, subscribers: list[Subscriber], run_date: date) -> Plan:
    entries = []
    for subscriber in subscribers:
        entries = entries + [Entry(to=subscriber.email, subject=issue.subject, text=fill(issue, subscriber))]
    return Plan(run_date=run_date, entries=entries)


def write_plan(issue: Issue, subscribers: list[Subscriber], run_date: date, path: str) -> list[str]:
    # The check runs first. If it finds problems, no plan is written.
    problems = check_issue(issue)
    if problems != []:
        return problems
    plan = build_plan(issue, subscribers, run_date)
    with open(path, "w") as file:
        file.write(plan.model_dump_json(indent=2))
    return []
