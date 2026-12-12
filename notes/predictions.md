# Predictions

Before running new code, write what you think will happen. After running it, write what
actually happened and what surprised you.

| Step | My prediction | What actually happened | What I learned |
|------|---------------|------------------------|----------------|
| 1: count subscribers | 24 subscribers in total; 8 in each group (tea-curious, gift-buyers, daily-drinkers) | | |
| 1: run checks.py with placeholder functions | All checks passed | Stopped on the first check: `AssertionError: expected 24 subscribers in total` | |
| 1: run checks.py with real counting code | All checks passed | `All checks passed!` | |
| 1: `uv run mailroom subscribers` | Total: 24, then 8 for each group | Exactly that: Total: 24 / tea-curious: 8 / gift-buyers: 8 / daily-drinkers: 8 | |
| 1: `uv run mailroom` with nothing after | Usage: uv run mailroom subscribers | Exactly that | |
