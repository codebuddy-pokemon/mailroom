# Tests for Mailroom. Each test is one behavior, with an answer Mevrick expects.
# Run with: uv run pytest

from datetime import date

from mailroom import count_subscribers, count_in_group, is_new, count_new, first_monday, check_subject

PATH = "data/subscribers.csv"
RUN_DATE = date(2026, 11, 20)


# Step 1: counting subscribers

def test_there_are_24_subscribers_in_total():
    assert count_subscribers(PATH) == 24


def test_there_are_8_tea_curious_subscribers():
    assert count_in_group(PATH, "tea-curious") == 8


def test_there_are_8_gift_buyers():
    assert count_in_group(PATH, "gift-buyers") == 8


def test_there_are_8_daily_drinkers():
    assert count_in_group(PATH, "daily-drinkers") == 8


# Step 2: who is new, and when do we send?

def test_joining_exactly_30_days_ago_counts_as_new():
    assert is_new(date(2026, 10, 21), RUN_DATE) == True


def test_7_subscribers_are_new_on_20_nov_2026():
    assert count_new(PATH, RUN_DATE) == 7


def test_first_monday_of_december_2026_is_the_7th():
    assert first_monday(2026, 12) == date(2026, 12, 7)


def test_first_monday_of_january_2027_is_the_4th():
    assert first_monday(2027, 1) == date(2027, 1, 4)


# Step 5: is this subject line OK? (rule 1: 50 characters or fewer)
# Mevrick's six cases. The expected answers never change.

def test_an_empty_subject_is_one_problem():
    issue = "Subject: \nPreview: Hello\n"
    assert check_subject(issue) == ["subject is empty"]


def test_a_subject_of_exactly_50_characters_is_ok():
    issue = "Subject: Steep Club: five autumn teas to try this November!\nPreview: Hello\n"
    assert check_subject(issue) == []


def test_a_subject_of_51_characters_is_too_long():
    issue = "Subject: Steep Club: five autumn teas to try this November!!\nPreview: Hello\n"
    assert check_subject(issue) == ["subject is longer than 50 characters"]


def test_an_issue_with_no_subject_line_is_one_problem():
    issue = "Preview: Hello\n\nHi {{first_name}},\n"
    assert check_subject(issue) == ["subject line is missing"]


def test_the_real_issue_01_subject_is_ok():
    with open("issues/issue-01.md") as file:
        issue = file.read()
    assert check_subject(issue) == []


def test_a_subject_of_68_characters_is_too_long():
    issue = "Subject: Founding members of The Steep Club get their very first tea box free\nPreview: Hello\n"
    assert check_subject(issue) == ["subject is longer than 50 characters"]


# Step 5 Modify: Mevrick's two extra cases.

def test_a_subject_that_is_not_the_first_line_is_one_problem():
    issue = "Preview: Hello\nSubject: The Steep Club opens Monday\n"
    assert check_subject(issue) == ["subject is not the first line"]


def test_a_lowercase_subject_line_counts_as_missing():
    issue = "subject: The Steep Club opens Monday\nPreview: Hello\n"
    assert check_subject(issue) == ["subject line is missing"]
