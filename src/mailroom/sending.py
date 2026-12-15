# Sending: talk to the mail server's REST API. Practice server only.
import os
from urllib.parse import urlparse

import httpx

FROM = "onboarding@resend.dev"


class SendRefused(Exception):
    # A guard said no. No request was made.
    pass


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
    response = httpx.post(
        url + "/emails",
        headers={"Authorization": "Bearer " + api_key()},
        json=email_body(to, subject, text),
    )
    return response.status_code, response.json().get("id", "")


def get_email(email_id: str) -> dict[str, str]:
    # GET the email back from the server: its status (like "delivered") and when it was created.
    url = api_url()
    problem = check_address(url)
    if problem != "":
        raise SendRefused(problem)
    response = httpx.get(url + "/emails/" + email_id, headers={"Authorization": "Bearer " + api_key()})
    email = response.json()
    return {"status": str(email.get("status", "")), "created_at": str(email.get("created_at", ""))}
