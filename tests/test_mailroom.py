# Tests for Mailroom. Each test is one behavior, with an answer Mevrick expects.
# Run with: uv run pytest

from datetime import date

from mailroom.subscribers import read_subscribers, import_subscribers, import_with_our_rules, count_subscribers, count_in_group, is_new, count_new
from mailroom.send_date import first_monday, read_run_date, BadRunDate
from mailroom.checks import check_subject, check_issue, check_issue_with_lines, check_link
from mailroom.guard import guard
from mailroom.commands import take_subscribers_option, MissingSubscribersFile
from mailroom.issue import Issue, read_issue
from mailroom.plan import write_plan, read_plan, check_plan
from mailroom.report import Sent, SentLog, group_counts, failures
from mailroom.sending import SendRefused, SendFailed, check_address, check_recipient, email_body, send_email, get_email, explain, run_limited, is_worth_retrying, with_retry, idempotency_key

PATH = "data/subscribers.csv"
RUN_DATE = date(2026, 11, 20)


# Step 1: counting subscribers

def test_there_are_24_subscribers_in_total() -> None:
    assert count_subscribers(read_subscribers(PATH)) == 24


def test_there_are_8_tea_curious_subscribers() -> None:
    assert count_in_group(read_subscribers(PATH), "tea-curious") == 8


def test_there_are_8_gift_buyers() -> None:
    assert count_in_group(read_subscribers(PATH), "gift-buyers") == 8


def test_there_are_8_daily_drinkers() -> None:
    assert count_in_group(read_subscribers(PATH), "daily-drinkers") == 8


# Step 2: who is new, and when do we send?

def test_joining_exactly_30_days_ago_counts_as_new() -> None:
    assert is_new(date(2026, 10, 21), RUN_DATE) == True


def test_7_subscribers_are_new_on_20_nov_2026() -> None:
    assert count_new(read_subscribers(PATH), RUN_DATE) == 7


def test_first_monday_of_december_2026_is_the_7th() -> None:
    assert first_monday(2026, 12) == date(2026, 12, 7)


def test_first_monday_of_january_2027_is_the_4th() -> None:
    assert first_monday(2027, 1) == date(2027, 1, 4)


# Step 5: is this subject line OK? (rule 1: 50 characters or fewer)
# Mevrick's six cases. The expected answers never change.

def test_an_empty_subject_is_one_problem() -> None:
    issue = "Subject: \nPreview: Hello\n"
    assert check_subject(Issue(issue)) == ["subject is empty"]


def test_a_subject_of_exactly_50_characters_is_ok() -> None:
    issue = "Subject: Steep Club: five autumn teas to try this November!\nPreview: Hello\n"
    assert check_subject(Issue(issue)) == []


def test_a_subject_of_51_characters_is_too_long() -> None:
    issue = "Subject: Steep Club: five autumn teas to try this November!!\nPreview: Hello\n"
    assert check_subject(Issue(issue)) == ["subject is longer than 50 characters"]


def test_an_issue_with_no_subject_line_is_one_problem() -> None:
    issue = "Preview: Hello\n\nHi {{first_name}},\n"
    assert check_subject(Issue(issue)) == ["subject line is missing"]


def test_the_real_issue_01_subject_is_ok() -> None:
    with open("issues/issue-01.md") as file:
        issue = file.read()
    assert check_subject(Issue(issue)) == []


def test_a_subject_of_68_characters_is_too_long() -> None:
    issue = "Subject: Founding members of The Steep Club get their very first tea box free\nPreview: Hello\n"
    assert check_subject(Issue(issue)) == ["subject is longer than 50 characters"]


# Step 5 Modify: Mevrick's two extra cases.

def test_a_subject_that_is_not_the_first_line_is_one_problem() -> None:
    issue = "Preview: Hello\nSubject: The Steep Club opens Monday\n"
    assert check_subject(Issue(issue)) == ["subject is not the first line"]


def test_a_lowercase_subject_line_counts_as_missing() -> None:
    issue = "subject: The Steep Club opens Monday\nPreview: Hello\n"
    assert check_subject(Issue(issue)) == ["subject line is missing"]


# Step 7: how long is an emoji? Mevrick's decision: length is what len() counts.
# The thumbs-up with a skin tone is 2 code points, so len() gives 51,
# even though a reader sees 50.
def test_an_emoji_with_a_skin_tone_counts_as_2_so_this_subject_is_too_long() -> None:
    issue = "Subject: 👍🏽 Thanks for joining The Steep Club, box is on us!\nPreview: Hello\n"
    assert check_subject(Issue(issue)) == ["subject is longer than 50 characters"]


# Step 6: the rest of the rules (rules 2 to 5). Mevrick's nine cases.
# Each case starts from the real issue-01 and changes one part with replace.
# The expected answers never change.

with open("issues/issue-01.md") as file:
    ISSUE_01 = file.read()

PREVIEW_01 = "Preview: Your monthly tea box, chosen by our blenders. Founding members get the first box free."
GREETING_01 = "Hi {{first_name}},"
LINK_01 = "[Join The Steep Club](https://kettlebird.example/steep-club)"
FOOTER_01 = "You're getting this because you joined the Kettlebird Tea waitlist.\nKettlebird Tea, {{company_address}} · Unsubscribe: {{unsubscribe_url}}"
UNSUBSCRIBE_01 = "Kettlebird Tea, {{company_address}} · Unsubscribe: {{unsubscribe_url}}"


def test_case_1_the_real_issue_01_has_no_problems() -> None:
    assert check_issue(Issue(ISSUE_01)) == []


def test_case_2_a_preview_of_exactly_90_characters_is_ok() -> None:
    # The preview text after "Preview: " is 90 characters.
    preview = "Preview: Your monthly tea box, chosen by our blenders. Founding members get their first box free!!!"
    issue = ISSUE_01.replace(PREVIEW_01, preview)
    assert check_issue(Issue(issue)) == []


def test_case_3_a_preview_of_91_characters_is_too_long() -> None:
    preview = "Preview: Your monthly tea box, chosen by our blenders. Founding members get their first box free!!!!"
    issue = ISSUE_01.replace(PREVIEW_01, preview)
    assert check_issue(Issue(issue)) == ["preview is longer than 90 characters"]


def test_case_4_no_preview_line_as_the_second_line_is_one_problem() -> None:
    issue = ISSUE_01.replace(PREVIEW_01 + "\n", "")
    assert check_issue(Issue(issue)) == ["preview line is missing"]


def test_case_5_hi_there_with_no_first_name_is_one_problem() -> None:
    issue = ISSUE_01.replace(GREETING_01, "Hi there,")
    assert check_issue(Issue(issue)) == ["greeting has no {{first_name}}"]


def test_case_6_two_links_one_of_them_http_is_two_problems() -> None:
    # Step 24: Mevrick changed this answer from 1 problem to 2, because an http:// link
    # is now a problem of its own.
    two_links = LINK_01 + "\n\n[Read our blog](http://kettlebird.example/blog)"
    issue = ISSUE_01.replace(LINK_01, two_links)
    assert check_issue(Issue(issue)) == ["there must be exactly one link", "the link must start with https://"]


def test_case_7_no_link_at_all_is_one_problem() -> None:
    issue = ISSUE_01.replace(LINK_01, "")
    assert check_issue(Issue(issue)) == ["there must be exactly one link"]


def test_case_8_no_footer_and_no_greeting_is_two_problems() -> None:
    issue = ISSUE_01.replace(GREETING_01, "").replace(FOOTER_01, "")
    assert check_issue(Issue(issue)) == ["greeting has no {{first_name}}", "footer is missing"]


def test_case_9_footer_with_no_unsubscribe_line_is_one_problem() -> None:
    issue = ISSUE_01.replace(UNSUBSCRIBE_01, "")
    assert check_issue(Issue(issue)) == ["footer is missing"]


# Step 6: Mevrick's sign-off case (rule 5: a sign-off, then the footer).

def test_case_10_no_steep_well_line_is_one_problem() -> None:
    issue = ISSUE_01.replace("Steep well,\n", "")
    assert check_issue(Issue(issue)) == ["sign-off is missing"]


# Step 6 Modify: a line number beside each problem.
# Mevrick's answers: a problem on a line shows "line N: ", a missing thing shows no number.

def test_a_91_character_preview_points_at_line_2() -> None:
    preview = "Preview: Your monthly tea box, chosen by our blenders. Founding members get their first box free!!!!"
    issue = ISSUE_01.replace(PREVIEW_01, preview)
    assert check_issue_with_lines(Issue(issue)) == ["line 2: preview is longer than 90 characters"]


def test_two_links_point_at_the_second_link_line() -> None:
    # The extra link lands on line 12, after the first link and a blank line.
    two_links = LINK_01 + "\n\n[Read our blog](http://kettlebird.example/blog)"
    issue = ISSUE_01.replace(LINK_01, two_links)
    # Step 24: Mevrick chose "same as case 6, if the link is http it should say so".
    assert check_issue_with_lines(Issue(issue)) == [
        "line 12: there must be exactly one link",
        "line 12: the link must start with https://",
    ]


def test_a_missing_greeting_has_no_line_number() -> None:
    issue = ISSUE_01.replace(GREETING_01, "Hi there,")
    assert check_issue_with_lines(Issue(issue)) == ["greeting has no {{first_name}}"]


# Step 6 Check review: {{first_name}} must be on the greeting line, not anywhere.

def test_case_11_first_name_only_at_the_end_is_one_problem() -> None:
    thanks = LINK_01 + "\n\nThanks, {{first_name}}!"
    issue = ISSUE_01.replace(GREETING_01, "Hi there,").replace(LINK_01, thanks)
    assert check_issue(Issue(issue)) == ["greeting has no {{first_name}}"]


# Step 7 Modify: Mevrick decided an empty preview is a problem, like an empty subject.

def test_case_13_an_empty_preview_is_one_problem() -> None:
    issue = ISSUE_01.replace(PREVIEW_01, "Preview:")
    assert check_issue(Issue(issue)) == ["preview is empty"]


# Step 9: a teammate passed the run date as text. pyright caught it; we fixed the call, not the hint.

def test_is_new_after_fixing_the_text_run_date() -> None:
    assert is_new(date(2026, 10, 21), date(2026, 11, 20)) == True


# Step 10: a Subscriber and an Issue are things (the guide's cases).

def test_issue_01_has_one_link_to_the_steep_club() -> None:
    issue = read_issue("issues/issue-01.md")
    assert issue.links == ["https://kettlebird.example/steep-club"]


def test_personalize_puts_ayesha_in_and_leaves_the_unsubscribe_url() -> None:
    text = read_issue("issues/issue-01.md").personalize("Ayesha")
    assert "Hi Ayesha," in text
    assert "{{first_name}}" not in text
    assert "{{unsubscribe_url}}" in text


# Step 10 Modify: full_name (the guide's case).

def test_ayeshas_full_name_is_ayesha_khan() -> None:
    ayesha = read_subscribers(PATH)[0]
    assert ayesha.full_name == "Ayesha Khan"


# Step 11: Marketing's new sign-ups go through the model (predictions in notes/predictions.md).
SIGNUPS = "data/new-signups.csv"


def test_the_model_accepts_maria_sara_tom_and_ines() -> None:
    accepted, rejected = import_subscribers(SIGNUPS)
    names = []
    for subscriber in accepted:
        names = names + [subscriber.first_name]
    assert names == ["Maria", "Sara", "Tom", "Ines"]


def test_the_model_rejects_omar_lena_kofi_and_hana() -> None:
    accepted, rejected = import_subscribers(SIGNUPS)
    names = []
    for row in rejected:
        names = names + [row.first_name]
    assert names == ["Omar", "Lena", "Kofi", "Hana"]


# Step 12: our own rules check the meaning, after the model checks the shape (the guide's case).

def test_with_our_rules_only_maria_and_ines_are_accepted() -> None:
    accepted, rejected = import_with_our_rules(SIGNUPS, RUN_DATE)
    names = []
    for subscriber in accepted:
        names = names + [subscriber.first_name]
    assert names == ["Maria", "Ines"]


def test_with_our_rules_sara_and_tom_are_rejected_for_our_reasons() -> None:
    accepted, rejected = import_with_our_rules(SIGNUPS, RUN_DATE)
    reasons = []
    for row in rejected:
        if row.first_name in ["Sara", "Tom"]:
            reasons = reasons + [row.first_name + " - " + row.reason]
    assert reasons == ["Sara - email: not an @example.com address", "Tom - joined_on: after the run date"]


# Step 13: bad data is a report, not a crash (the guide's case).

def test_new_signups_give_2_good_subscribers_and_6_problems() -> None:
    accepted, rejected = import_with_our_rules(SIGNUPS, RUN_DATE)
    assert len(accepted) == 2
    assert len(rejected) == 6


def test_every_problem_has_its_row() -> None:
    accepted, rejected = import_with_our_rules(SIGNUPS, RUN_DATE)
    rows = []
    for problem in rejected:
        rows = rows + [problem.row]
    assert rows == [3, 4, 5, 6, 7, 8]


# Step 14: see the send before it happens (the guide's cases).
# tmp_path is a fresh empty folder pytest gives each test, so tests never touch outbox/.
import json
from pathlib import Path


def test_the_dry_run_plan_has_24_entries_and_starts_with_ayesha(tmp_path: Path) -> None:
    subscribers, rejected = import_subscribers(PATH)
    plan_path = str(tmp_path / "plan.json")
    problems = write_plan(read_issue("issues/issue-01.md"), subscribers, date(2026, 12, 7), plan_path)
    assert problems == []
    with open(plan_path) as file:
        plan = json.load(file)
    assert len(plan["entries"]) == 24
    assert plan["entries"][0]["to"] == "ayesha.khan@example.com"
    assert "Hi Ayesha" in plan["entries"][0]["text"]


def test_an_issue_that_fails_the_check_writes_no_plan(tmp_path: Path) -> None:
    subscribers, rejected = import_subscribers(PATH)
    plan_path = tmp_path / "plan.json"
    bad_issue = Issue(ISSUE_01.replace(GREETING_01, "Hi there,"))
    problems = write_plan(bad_issue, subscribers, date(2026, 12, 7), str(plan_path))
    assert problems == ["greeting has no {{first_name}}"]
    assert not plan_path.exists()


def test_a_60_character_subject_edited_into_the_plan_is_caught(tmp_path: Path) -> None:
    subscribers, rejected = import_subscribers(PATH)
    plan_path = str(tmp_path / "plan.json")
    write_plan(read_issue("issues/issue-01.md"), subscribers, date(2026, 12, 7), plan_path)
    with open(plan_path) as file:
        plan = json.load(file)
    plan["entries"][0]["subject"] = "The Steep Club opens Monday, and your first box is on us!!!!"
    with open(plan_path, "w") as file:
        json.dump(plan, file)
    assert check_plan(read_plan(plan_path)) == ["entry 1: subject is longer than 50 characters"]


# Step 15: send one email, to the practice server only (the guide's cases).
# None of these tests need the server: the guards refuse before any request.
import pytest


def test_the_practice_server_on_localhost_is_allowed() -> None:
    assert check_address("http://localhost:4000") == ""


def test_the_real_email_service_is_refused() -> None:
    assert check_address("https://api.resend.com") == "refusing to send: https://api.resend.com is not localhost"


def test_resend_dev_and_example_com_recipients_are_allowed() -> None:
    assert check_recipient("delivered@resend.dev") == ""
    assert check_recipient("ayesha.khan@example.com") == ""


def test_a_gmail_recipient_is_refused() -> None:
    assert check_recipient("sara.ali@gmail.com") == "refusing to send: sara.ali@gmail.com is not at @example.com or @resend.dev"


def test_the_request_body_has_from_to_subject_and_text() -> None:
    assert email_body("delivered@resend.dev", "Hi", "Hello") == {
        "from": "onboarding@resend.dev",
        "to": "delivered@resend.dev",
        "subject": "Hi",
        "text": "Hello",
    }


def test_sending_to_gmail_is_refused_before_any_request(monkeypatch: pytest.MonkeyPatch) -> None:
    # Point at an address where nothing listens: if a request were made, it would fail differently.
    monkeypatch.setenv("RESEND_API_URL", "http://localhost:1")
    with pytest.raises(SendRefused):
        send_email("sara.ali@gmail.com", "Hi", "Hello")


def test_sending_to_the_real_service_is_refused_before_any_request(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RESEND_API_URL", "https://api.resend.com")
    with pytest.raises(SendRefused):
        send_email("delivered@resend.dev", "Hi", "Hello")


# Step 16: when the server says no, each failure gets its own plain message (Mevrick's answers).

def test_no_subject_says_fix_the_issue_file() -> None:
    body = {"statusCode": 422, "name": "validation_error", "message": "Missing required field: subject"}
    assert explain(422, body, "") == "the email has no subject, fix the issue file"


def test_a_404_says_the_email_was_not_found() -> None:
    body = {"statusCode": 404, "name": "not_found", "message": "Email not found"}
    assert explain(404, body, "does-not-exist") == "that email was not found on the server"


def test_a_200_is_not_a_failure() -> None:
    assert explain(200, {"id": "abc"}, "") == ""


def test_no_server_asks_if_it_is_running(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RESEND_API_URL", "http://localhost:4999")
    with pytest.raises(SendFailed) as failure:
        get_email("abc")
    assert str(failure.value) == "cant reach the mail server, is it running?"


# Step 16 Modify: a 401 from the real service (Mevrick's answer).

def test_a_401_says_the_api_key_is_wrong() -> None:
    body = {"statusCode": 401, "name": "validation_error", "message": "API key is invalid"}
    assert explain(401, body, "") == "your api key is wrong, check .env"


# Step 17: many at once, with a limit (the guide's cases). No server needed:
# a pretend send waits a little and records how many are running at the same time.
import asyncio


def test_at_once_keeps_the_order_and_never_runs_more_than_5() -> None:
    running = [0]
    most = [0]

    async def pretend_send(number: int) -> int:
        running[0] = running[0] + 1
        most[0] = max(most[0], running[0])
        # Later numbers finish sooner, so the order would break if it were not kept.
        await asyncio.sleep(0.01 * (24 - number))
        running[0] = running[0] - 1
        return number

    numbers = list(range(24))
    results = asyncio.run(run_limited(numbers, pretend_send, 5))
    assert results == numbers
    assert most[0] == 5


# Step 18: our own retry, and an idempotency key on every send. No server needed:
# a pretend attempt gives back the answers we choose, and a pretend sleep records the waits.
import httpx


def test_only_answers_that_can_succeed_later_are_worth_retrying() -> None:
    assert is_worth_retrying(429) == True
    assert is_worth_retrying(503) == True
    assert is_worth_retrying(422) == False
    assert is_worth_retrying(404) == False
    assert is_worth_retrying(200) == False


def test_503_503_200_succeeds_on_the_third_try_waiting_1_then_2_seconds() -> None:
    answers = [503, 503, 200]
    waits = []

    def attempt() -> tuple[int, dict[str, object]]:
        return answers.pop(0), {}

    def pretend_sleep(seconds: float) -> None:
        waits.append(seconds)

    status_code, answer = with_retry(attempt, pretend_sleep)
    assert status_code == 200
    assert waits == [1.0, 2.0]


def test_a_422_is_tried_once() -> None:
    tries = [0]

    def attempt() -> tuple[int, dict[str, object]]:
        tries[0] = tries[0] + 1
        return 422, {"message": "Missing required field: subject"}

    status_code, answer = with_retry(attempt, lambda seconds: None)
    assert status_code == 422
    assert tries[0] == 1


def test_no_connection_every_time_gives_up_after_3_tries() -> None:
    tries = [0]

    def attempt() -> tuple[int, dict[str, object]]:
        tries[0] = tries[0] + 1
        raise httpx.ConnectError("Connection refused")

    with pytest.raises(httpx.ConnectError):
        with_retry(attempt, lambda seconds: None)
    assert tries[0] == 3


def test_the_idempotency_key_is_made_from_the_issue_and_the_recipient() -> None:
    assert idempotency_key("issue-01", "ayesha.khan@example.com") == "issue-01/ayesha.khan@example.com"


# Mevrick's choices after Step 18.

def test_a_timeout_is_not_retried() -> None:
    # Mevrick: only retry when there is no connection, or a 429 or 5xx.
    tries = [0]

    def attempt() -> tuple[int, dict[str, object]]:
        tries[0] = tries[0] + 1
        raise httpx.ReadTimeout("too slow")

    with pytest.raises(httpx.ReadTimeout):
        with_retry(attempt, lambda seconds: None)
    assert tries[0] == 1


def test_without_a_run_date_import_still_checks_example_com() -> None:
    # Mevrick: always check @example.com, so Sara's gmail can never slip in.
    # With no run date there is no date rule, so Tom stays.
    accepted, rejected = import_with_our_rules(SIGNUPS, None)
    names = []
    for subscriber in accepted:
        names = names + [subscriber.first_name]
    assert names == ["Maria", "Tom", "Ines"]


def test_a_run_date_that_is_not_real_is_one_sentence() -> None:
    with pytest.raises(BadRunDate) as failure:
        read_run_date("2026-13-40")
    assert str(failure.value) == "run date 2026-13-40 is not a real date"


# Step 19: the report after a send (the guide's case). No server needed:
# the log is the one a send to all 24 subscribers writes when every email goes out.

def test_after_a_send_to_all_24_the_report_says_8_per_group_and_no_failures() -> None:
    subscribers, rejected = import_subscribers(PATH)
    records = []
    number = 0
    for subscriber in subscribers:
        number = number + 1
        records = records + [Sent(to=subscriber.email, id="id-" + str(number), status="sent")]
    log = SentLog(records=records)
    assert group_counts(log, subscribers) == {"tea-curious": 8, "gift-buyers": 8, "daily-drinkers": 8}
    assert failures(log) == []


# Step 20: the preview must not repeat the subject (Mevrick's cases).

def test_a_preview_exactly_the_same_as_the_subject_is_one_problem() -> None:
    issue = ISSUE_01.replace(PREVIEW_01, "Preview: The Steep Club opens Monday")
    assert check_issue(Issue(issue)) == ["preview repeats the subject"]


def test_a_preview_with_only_different_capitals_also_repeats_the_subject() -> None:
    issue = ISSUE_01.replace(PREVIEW_01, "Preview: the steep club opens monday")
    assert check_issue(Issue(issue)) == ["preview repeats the subject"]


def test_the_real_issue_01_preview_does_not_repeat_its_subject() -> None:
    assert check_issue(Issue(ISSUE_01)) == []


# Step 24: the link must be https:// (Mevrick's cases).

def test_an_issue_with_one_http_link_has_one_problem() -> None:
    issue = ISSUE_01.replace("](https://", "](http://")
    assert check_issue(Issue(issue)) == ["the link must start with https://"]


def test_the_http_problem_points_at_the_link_line() -> None:
    issue = ISSUE_01.replace("](https://", "](http://")
    assert check_issue_with_lines(Issue(issue)) == ["line 10: the link must start with https://"]


def test_the_real_issue_01_link_is_https() -> None:
    assert check_link(Issue(ISSUE_01)) == []


# Step 25: mailroom guard (the guide's cases). A Claude Code hook sends the tool call as JSON.

def hook_json(tool_name: str, to: str) -> str:
    return '{"tool_name": "' + tool_name + '", "tool_input": {"to": "' + to + '", "subject": "Hi", "text": "Hello"}}'


def test_the_guard_refuses_gmail_with_a_reason() -> None:
    assert guard(hook_json("mcp__resend__send-email", "sara.ali@gmail.com")) == "refusing to send: sara.ali@gmail.com is not at @example.com or @resend.dev"


def test_the_guard_allows_a_practice_address() -> None:
    assert guard(hook_json("mcp__resend__send-email", "delivered@resend.dev")) == ""


def test_the_guard_allows_another_tool() -> None:
    assert guard(hook_json("mcp__resend__list-emails", "sara.ali@gmail.com")) == ""


def test_the_guard_checks_cc_bcc_and_every_email_in_a_batch() -> None:
    first = '{"to": ["delivered@resend.dev"], "subject": "Hi", "text": "Hello"}'
    second = '{"to": "maria@example.com", "bcc": "Sara <sara.ali@gmail.com>", "subject": "Hi", "text": "Hello"}'
    batch = '{"tool_name": "mcp__resend__send-batch-emails", "tool_input": {"emails": [' + first + ", " + second + "]}}"
    assert guard(batch) == "refusing to send: sara.ali@gmail.com is not at @example.com or @resend.dev"


def test_subscribers_option_gives_the_file_and_the_other_words() -> None:
    assert take_subscribers_option(["subscribers", "--subscribers", "leads/list.csv"]) == ("leads/list.csv", ["subscribers"])
    assert take_subscribers_option(["subscribers"]) == ("data/subscribers.csv", ["subscribers"])


# Step 25: Mevrick's answers after the review.

def test_the_guard_blocks_text_that_is_not_a_tool_call() -> None:
    # Mevrick: "block anything it cant read, better safe".
    assert guard("not json") == "could not read the tool call, so it was blocked to be safe"


def test_the_guard_blocks_a_batch_it_cannot_read() -> None:
    batch = '{"tool_name": "mcp__resend__send-batch-emails", "tool_input": {"emails": "sara.ali@gmail.com"}}'
    assert guard(batch) == "could not read the addresses in send-batch-emails, so it was blocked to be safe"


def test_subscribers_option_with_no_file_stops_with_one_sentence() -> None:
    with pytest.raises(MissingSubscribersFile) as error:
        take_subscribers_option(["subscribers", "--subscribers"])
    assert str(error.value) == "--subscribers needs a csv file after it"
