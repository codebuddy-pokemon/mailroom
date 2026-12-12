# Checks for Mailroom. Each line is an answer Mevrick expects.
# Run with: uv run checks.py

from datetime import date

from mailroom import count_subscribers, count_in_group, is_new, count_new, first_monday

PATH = "data/subscribers.csv"

# Step 1: counting subscribers
assert count_subscribers(PATH) == 24, "expected 24 subscribers in total"
assert count_in_group(PATH, "tea-curious") == 8, "expected 8 tea-curious"
assert count_in_group(PATH, "gift-buyers") == 8, "expected 8 gift-buyers"
assert count_in_group(PATH, "daily-drinkers") == 8, "expected 8 daily-drinkers"

# Step 2: who is new, and when do we send?
RUN_DATE = date(2026, 11, 20)
assert is_new(date(2026, 10, 21), RUN_DATE) == True, "expected 21 Oct to count as new on 20 Nov (the edge is included)"
assert count_new(PATH, RUN_DATE) == 7, "expected 7 new subscribers on 20 Nov 2026"
assert first_monday(2026, 12) == date(2026, 12, 7), "expected the first Monday of December 2026 to be 7 Dec"
assert first_monday(2027, 1) == date(2027, 1, 4), "expected the first Monday of January 2027 to be 4 Jan"

print("All checks passed!")
