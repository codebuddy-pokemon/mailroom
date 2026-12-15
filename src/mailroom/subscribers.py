# Subscribers and dates: reading the list, counting, and who is new.
from dataclasses import dataclass
from datetime import date


@dataclass
class Subscriber:
    first_name: str
    last_name: str
    email: str
    group: str
    joined_on: date
    consent: str

    @property
    def full_name(self) -> str:
        return self.first_name + " " + self.last_name


def read_subscribers(path: str) -> list[Subscriber]:
    # The only place that knows the order of the columns in the file:
    # first_name,last_name,email,group,joined_on,consent
    with open(path) as file:
        lines = file.read().splitlines()
    subscribers = []
    # The first line is the header, not a subscriber.
    for line in lines[1:]:
        parts = line.split(",")
        subscriber = Subscriber(
            first_name=parts[0],
            last_name=parts[1],
            email=parts[2],
            group=parts[3],
            joined_on=date.fromisoformat(parts[4]),
            consent=parts[5],
        )
        subscribers = subscribers + [subscriber]
    return subscribers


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
