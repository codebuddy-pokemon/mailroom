# The same send as sending.send_email, written with the vendor's own library (the resend SDK).
# Kept to compare; Mailroom's commands use the httpx version.
import resend

from mailroom.sending import FROM, SendRefused, api_key, api_url, check_address, check_recipient


def send_email_sdk(to: str, subject: str, text: str) -> str:
    # Both guards first. The SDK's own default address is the REAL service
    # (resend/__init__.py: api_url defaults to https://api.resend.com), so we always set it ourselves.
    url = api_url()
    for problem in [check_address(url), check_recipient(to)]:
        if problem != "":
            raise SendRefused(problem)
    resend.api_url = url
    resend.api_key = api_key()
    email = resend.Emails.send({"from": FROM, "to": to, "subject": subject, "text": text})
    return email["id"]
