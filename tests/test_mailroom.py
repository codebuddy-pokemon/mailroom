# Tests for Mailroom. Each test is one behavior, with an answer Mevrick expects.
# Run with: uv run pytest

from datetime import date

from mailroom import count_subscribers, count_in_group, is_new, count_new, first_monday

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
