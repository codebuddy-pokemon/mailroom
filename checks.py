# Checks for Mailroom. Each line is an answer Mevrick expects.
# Run with: uv run checks.py

from mailroom import count_subscribers, count_in_group

PATH = "data/subscribers.csv"

assert count_subscribers(PATH) == 24, "expected 24 subscribers in total"
assert count_in_group(PATH, "tea-curious") == 8, "expected 8 tea-curious"
assert count_in_group(PATH, "gift-buyers") == 8, "expected 8 gift-buyers"
assert count_in_group(PATH, "daily-drinkers") == 8, "expected 8 daily-drinkers"

print("All checks passed!")
