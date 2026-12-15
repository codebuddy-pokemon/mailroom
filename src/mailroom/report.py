# The report: what was sent, read back from outbox/sent.json.
from pydantic import BaseModel

from mailroom.subscribers import Subscriber


class Sent(BaseModel):
    # One email after the send: who it went to, the server's id, and "sent" or why it failed.
    to: str
    id: str
    status: str


class SentLog(BaseModel):
    records: list[Sent]


def write_sent(log: SentLog, path: str) -> None:
    with open(path, "w") as file:
        file.write(log.model_dump_json(indent=2))


def read_sent(path: str) -> SentLog:
    # JSON read from a file is outside data, so it goes through the model.
    with open(path) as file:
        return SentLog.model_validate_json(file.read())


def group_counts(log: SentLog, subscribers: list[Subscriber]) -> dict[str, int]:
    # How many emails each group got. Failed emails do not count.
    counts = {"tea-curious": 0, "gift-buyers": 0, "daily-drinkers": 0}
    for record in log.records:
        if record.status != "sent":
            continue
        for subscriber in subscribers:
            if subscriber.email == record.to:
                counts[subscriber.group] = counts[subscriber.group] + 1
    return counts


def failures(log: SentLog) -> list[Sent]:
    found = []
    for record in log.records:
        if record.status != "sent":
            found = found + [record]
    return found
