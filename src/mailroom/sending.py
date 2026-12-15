# Sending: talk to the mail server's REST API. Practice server only.
import asyncio
import os
import time
from collections.abc import Awaitable, Callable
from urllib.parse import urlparse

import httpx

from mailroom.report import Sent

FROM = "onboarding@resend.dev"


class SendRefused(Exception):
    # A guard said no. No request was made.
    pass


class SendFailed(Exception):
    # The request was made, and it failed. Never retried.
    pass


def explain(status_code: int, body: dict[str, object], email_id: str) -> str:
    # Turn a failed answer into one plain message, or "" if it worked.
    # Handle each status on purpose. A 4xx is our mistake, so it is never retried.
    if status_code < 400:
        return ""
    message = str(body.get("message", ""))
    if status_code == 404:
        return "that email was not found on the server"
    if status_code == 401:
        return "your api key is wrong, check .env"
    if status_code == 422 and "subject" in message:
        return "the email has no subject, fix the issue file"
    return "the server said no (" + str(status_code) + "): " + str(body.get("message", ""))


WAITS = [1.0, 2.0]


def is_worth_retrying(status_code: int) -> bool:
    # Retry only what can succeed later: too many requests (429) or a server error (5xx).
    # A 4xx means our request is wrong, so asking again gets the same answer.
    return status_code == 429 or status_code >= 500


def with_retry(
    attempt: Callable[[], tuple[int, dict[str, object]]],
    sleep: Callable[[float], None] = time.sleep,
    on_retry: Callable[[int, float], None] | None = None,
) -> tuple[int, dict[str, object]]:
    # At most 3 tries, waiting longer each time (WAITS). Retries only after no connection,
    # a 429 or a 5xx (Mevrick's rule: not after a timeout). Gives back the last answer, or raises the last connection error.
    try_number = 1
    while True:
        try:
            status_code, answer = attempt()
            if not is_worth_retrying(status_code) or try_number > len(WAITS):
                return status_code, answer
        except httpx.ConnectError:
            if try_number > len(WAITS):
                raise
        wait = WAITS[try_number - 1]
        if on_retry is not None:
            on_retry(try_number, wait)
        sleep(wait)
        try_number = try_number + 1


def idempotency_key(issue_name: str, to: str) -> str:
    # The same issue to the same person always gets the same key,
    # so a retry can never send them a second copy.
    return issue_name + "/" + to


def request(
    method: str,
    path: str,
    body: dict[str, str] | None,
    email_id: str,
    key: str = "",
    on_retry: Callable[[int, float], None] | None = None,
) -> tuple[int, dict[str, object]]:
    # One request, retried only when it can succeed later. Gives back the status code
    # and the JSON body, or raises SendFailed with a plain message.
    url = api_url()
    headers = {"Authorization": "Bearer " + api_key()}
    if key != "":
        headers["Idempotency-Key"] = key

    def attempt() -> tuple[int, dict[str, object]]:
        response = httpx.request(method, url + path, headers=headers, json=body)
        return response.status_code, response.json()

    try:
        status_code, answer = with_retry(attempt, time.sleep, on_retry)
    except httpx.ConnectError:
        raise SendFailed("cant reach the mail server, is it running?")
    except httpx.TimeoutException:
        raise SendFailed("the server at " + url + " did not answer in time")
    problem = explain(status_code, answer, email_id)
    if problem != "":
        raise SendFailed(problem)
    return status_code, answer


def api_url() -> str:
    # The server's address comes from the environment, never from the code.
    return os.environ.get("RESEND_API_URL", "http://localhost:4000")


def api_key() -> str:
    # The key comes from the environment too, never from the code.
    return os.environ.get("RESEND_API_KEY", "re_practice")


def check_address(url: str) -> str:
    # Guard 1: send only to a server on this computer.
    if urlparse(url).hostname in ["localhost", "127.0.0.1"]:
        return ""
    return "refusing to send: " + url + " is not localhost"


def check_recipient(to: str) -> str:
    # Guard 2: send only to practice addresses.
    if to.endswith("@example.com") or to.endswith("@resend.dev"):
        return ""
    return "refusing to send: " + to + " is not at @example.com or @resend.dev"


def email_body(to: str, subject: str, text: str) -> dict[str, str]:
    # The Python data that httpx turns into the JSON body of the request.
    return {"from": FROM, "to": to, "subject": subject, "text": text}


def send_email(
    to: str,
    subject: str,
    text: str,
    key: str = "",
    on_retry: Callable[[int, float], None] | None = None,
) -> tuple[int, str]:
    # Both guards run before any request. Gives back the status code and the email's id.
    url = api_url()
    for problem in [check_address(url), check_recipient(to)]:
        if problem != "":
            raise SendRefused(problem)
    status_code, answer = request("POST", "/emails", email_body(to, subject, text), "", key, on_retry)
    return status_code, str(answer.get("id", ""))


def get_email(email_id: str) -> dict[str, str]:
    # GET the email back from the server: its status (like "delivered") and when it was created.
    url = api_url()
    problem = check_address(url)
    if problem != "":
        raise SendRefused(problem)
    status_code, email = request("GET", "/emails/" + email_id, None, email_id)
    return {"status": str(email.get("status", "")), "created_at": str(email.get("created_at", ""))}


def send_one_by_one(emails: list[tuple[str, str, str]], latency: float, issue_name: str) -> list[Sent]:
    # Send each (to, subject, text) in turn. Wait `latency` seconds before each request,
    # to stand in for the internet. Gives back what happened to each email, in order.
    # One failed email is recorded and the rest carry on.
    results = []
    for to, subject, text in emails:
        time.sleep(latency)
        try:
            status_code, email_id = send_email(to, subject, text, idempotency_key(issue_name, to))
            results = results + [Sent(to=to, id=email_id, status="sent")]
        except SendFailed as error:
            results = results + [Sent(to=to, id="", status=str(error))]
    return results


async def run_limited[T, R](items: list[T], worker: Callable[[T], Awaitable[R]], limit: int) -> list[R]:
    # Run worker on every item at the same time, but never more than `limit` at once.
    # gather gives the results back in the items' order, whatever order they finish in.
    gate = asyncio.Semaphore(limit)

    async def one(item: T) -> R:
        async with gate:
            return await worker(item)

    return await asyncio.gather(*[one(item) for item in items])


async def send_at_once(emails: list[tuple[str, str, str]], latency: float, limit: int, issue_name: str) -> list[Sent]:
    # The same send as send_one_by_one, at most `limit` at a time. Gives back what happened
    # to each email, in order. One failed email is recorded and the rest carry on.
    url = api_url()
    for to, subject, text in emails:
        for problem in [check_address(url), check_recipient(to)]:
            if problem != "":
                raise SendRefused(problem)

    async with httpx.AsyncClient() as client:

        async def send(email: tuple[str, str, str]) -> Sent:
            to, subject, text = email
            # While this waits, the program starts or finishes the other sends.
            await asyncio.sleep(latency)
            try:
                response = await client.post(
                    url + "/emails",
                    headers={"Authorization": "Bearer " + api_key(), "Idempotency-Key": idempotency_key(issue_name, to)},
                    json=email_body(to, subject, text),
                )
            except httpx.ConnectError:
                return Sent(to=to, id="", status="cant reach the mail server, is it running?")
            answer = response.json()
            problem = explain(response.status_code, answer, "")
            if problem != "":
                return Sent(to=to, id="", status=problem)
            return Sent(to=to, id=str(answer.get("id", "")), status="sent")

        return await run_limited(emails, send, limit)
