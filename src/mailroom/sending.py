# Sending: talk to the mail server's REST API. Practice server only.
import os
from urllib.parse import urlparse

import httpx

FROM = "onboarding@resend.dev"


class SendRefused(Exception):
    # A guard said no. No request was made.
    pass


class SendFailed(Exception):
    # The request was made, and it failed. Never retried.
    pass


START_SERVER = "npx emulate@0.12.3 start --service resend"


def explain(status_code: int, body: dict[str, object], email_id: str) -> str:
    # Turn a failed answer into one plain message, or "" if it worked.
    # Handle each status on purpose. A 4xx is our mistake, so it is never retried.
    if status_code < 400:
        return ""
    if status_code == 404:
        return "unknown email id: " + email_id
    return "the server said no (" + str(status_code) + "): " + str(body.get("message", ""))


def request(method: str, path: str, body: dict[str, str] | None, email_id: str) -> tuple[int, dict[str, object]]:
    # One request, no retries. Gives back the status code and the JSON body, or raises SendFailed with a plain message.
    url = api_url()
    try:
        response = httpx.request(method, url + path, headers={"Authorization": "Bearer " + api_key()}, json=body)
    except httpx.ConnectError:
        raise SendFailed("the practice server is not running at " + url + ". Start it with: " + START_SERVER)
    answer = response.json()
    problem = explain(response.status_code, answer, email_id)
    if problem != "":
        raise SendFailed(problem)
    return response.status_code, answer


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


def send_email(to: str, subject: str, text: str) -> tuple[int, str]:
    # Both guards run before any request. Gives back the status code and the email's id.
    url = api_url()
    for problem in [check_address(url), check_recipient(to)]:
        if problem != "":
            raise SendRefused(problem)
    status_code, answer = request("POST", "/emails", email_body(to, subject, text), "")
    return status_code, str(answer.get("id", ""))


def get_email(email_id: str) -> dict[str, str]:
    # GET the email back from the server: its status (like "delivered") and when it was created.
    url = api_url()
    problem = check_address(url)
    if problem != "":
        raise SendRefused(problem)
    status_code, email = request("GET", "/emails/" + email_id, None, email_id)
    return {"status": str(email.get("status", "")), "created_at": str(email.get("created_at", ""))}
