# Subscribers and dates: reading the list, counting, and who is new.
from dataclasses import dataclass
from datetime import date
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, ValidationError


class Subscriber(BaseModel):
    # The model checks the shape of every field before any code uses it.
    first_name: str
    last_name: str
    email: EmailStr
    group: Literal["tea-curious", "gift-buyers", "daily-drinkers"]
    joined_on: date
    consent: str = Field(min_length=1)

    @property
    def full_name(self) -> str:
        return self.first_name + " " + self.last_name


COLUMNS = "first_name,last_name,email,group,joined_on,consent"


class WrongColumnsError(Exception):
    # The file's first line is not our columns, so no row can be read right.
    pass


@dataclass
class Rejected:
    # A row that was turned away, which row of the file it is, and why.
    # row is the line number in the file; the header is line 1.
    row: int
    first_name: str
    last_name: str
    reason: str


def subscriber_from_line(line: str) -> Subscriber:
    # The only place that knows the order of the columns in the file:
    # first_name,last_name,email,group,joined_on,consent
    parts = line.split(",")
    return Subscriber.model_validate(
        {
            "first_name": parts[0],
            "last_name": parts[1],
            "email": parts[2],
            "group": parts[3],
            "joined_on": parts[4],
            "consent": parts[5],
        }
    )


def read_subscribers(path: str) -> list[Subscriber]:
    with open(path) as file:
        lines = file.read().splitlines()
    subscribers = []
    # The first line is the header, not a subscriber.
    for line in lines[1:]:
        subscribers = subscribers + [subscriber_from_line(line)]
    return subscribers


def import_subscribers(path: str) -> tuple[list[Subscriber], list[Rejected]]:
    # Every row goes through the model. Good rows are accepted;
    # bad rows are rejected with their row and the model's reason, and the rest carry on.
    accepted_with_rows, rejected = read_rows(path)
    accepted = []
    for row, subscriber in accepted_with_rows:
        accepted = accepted + [subscriber]
    return accepted, rejected


def read_rows(path: str) -> tuple[list[tuple[int, Subscriber]], list[Rejected]]:
    # Like import_subscribers, but each accepted subscriber keeps its row number.
    # A missing file (FileNotFoundError) or wrong columns (WrongColumnsError) stop everything.
    with open(path) as file:
        lines = file.read().splitlines()
    if lines == [] or lines[0] != COLUMNS:
        raise WrongColumnsError(path)
    accepted = []
    rejected = []
    row = 1
    for line in lines[1:]:
        row = row + 1
        parts = line.split(",")
        if len(parts) != 6:
            rejected = rejected + [Rejected(row, parts[0], "", "row has " + str(len(parts)) + " fields, not 6")]
            continue
        try:
            accepted = accepted + [(row, subscriber_from_line(line))]
        except ValidationError as error:
            reasons = []
            for problem in error.errors():
                reasons = reasons + [str(problem["loc"][0]) + ": " + problem["msg"]]
            rejected = rejected + [Rejected(row, parts[0], parts[1], "; ".join(reasons))]
    return accepted, rejected


def our_rules(subscriber: Subscriber, run_date: date | None) -> str:
    # Our own rules check the meaning. The model already checked the shape.
    # Gives back the reason a row is wrong for us, or "" if it is fine.
    if not subscriber.email.endswith("@example.com"):
        return "email: not an @example.com address"
    # With no run date there is nothing to compare, so only the email rule runs.
    if run_date is not None and subscriber.joined_on > run_date:
        return "joined_on: after the run date"
    return ""


def import_with_our_rules(path: str, run_date: date | None) -> tuple[list[Subscriber], list[Rejected]]:
    # First the model, then our own rules on every row the model accepted.
    accepted, rejected = read_rows(path)
    kept = []
    for row, subscriber in accepted:
        reason = our_rules(subscriber, run_date)
        if reason == "":
            kept = kept + [subscriber]
        else:
            rejected = rejected + [Rejected(row, subscriber.first_name, subscriber.last_name, reason)]
    return kept, rejected


def count_subscribers(subscribers: list[Subscriber]) -> int:
    return len(subscribers)


def count_in_group(subscribers: list[Subscriber], group: str) -> int:
    count = 0
    for subscriber in subscribers:
        if subscriber.group == group:
            count = count + 1
    return count


def is_new(joined_on: date, run_date: date) -> bool:
    # New means joined 0 to 30 days before the run date. Day 30 is included.
    gap = run_date - joined_on
    return 0 <= gap.days <= 30


def count_new(subscribers: list[Subscriber], run_date: date) -> int:
    count = 0
    for subscriber in subscribers:
        if is_new(subscriber.joined_on, run_date):
            count = count + 1
    return count
