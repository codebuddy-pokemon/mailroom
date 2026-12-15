# The guard: a Claude Code hook sends us its tool call as JSON, and we say yes or no.
# It uses the same recipient rule as sending.py, so there is one copy of the rule.
from pydantic import BaseModel, ValidationError

from mailroom.sending import check_recipient

# The tools that send email. Every other tool is not ours to judge.
CHECKED_TOOLS = ["send-email", "send-batch-emails"]


class HookCall(BaseModel):
    # What a PreToolUse hook sends: the tool's name and what Claude passed to it.
    tool_name: str
    tool_input: dict[str, object] = {}


class EmailCall(BaseModel):
    # One email. to, cc and bcc can each be one address or a list of them.
    to: str | list[str] = []
    cc: str | list[str] = []
    bcc: str | list[str] = []


class BatchCall(BaseModel):
    emails: list[EmailCall]


def as_list(field: str | list[str]) -> list[str]:
    if isinstance(field, str):
        return [field]
    return field


def bare_address(value: str) -> str:
    # "Sara <sara.ali@gmail.com>" becomes "sara.ali@gmail.com".
    if "<" in value and ">" in value:
        value = value.split("<")[1].split(">")[0]
    return value.strip().lower()


def guard(text: str) -> str:
    # Returns "" when the call may go ahead, or the reason it may not.
    try:
        call = HookCall.model_validate_json(text)
    except ValidationError:
        return "could not read the tool call, so it was blocked to be safe"
    # "mcp__resend__send-email" becomes "send-email".
    parts = call.tool_name.split("__")
    name = parts[len(parts) - 1]
    if name not in CHECKED_TOOLS:
        return ""
    try:
        if name == "send-batch-emails":
            emails = BatchCall.model_validate(call.tool_input).emails
        else:
            emails = [EmailCall.model_validate(call.tool_input)]
    except ValidationError:
        return "could not read the addresses in " + name + ", so it was blocked to be safe"
    for email in emails:
        for field in [email.to, email.cc, email.bcc]:
            for value in as_list(field):
                reason = check_recipient(bare_address(value))
                if reason != "":
                    return reason
    return ""
