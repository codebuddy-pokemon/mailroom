# Reviewing a Mailroom pull request

What a reviewer checks, taken from [AGENTS.md](AGENTS.md). The checks on GitHub already run
the tests, pyright and `mailroom check`, so a reviewer starts with what no check can catch.

## First: what no test can catch

1. **One module per job.** New code goes in the module whose job it is: counting in
   `subscribers.py`, rules in `checks.py`, sending in `sending.py`, and so on. A new job gets a new module.
2. **Only the commands module prints.** Any `print(` outside `commands.py` is a problem.
3. **Pass Subscriber and Issue objects around**, never raw CSV rows or raw issue text.
   Column positions like `parts[3]` belong only in the code that reads the file.
4. **Data from outside goes through a model** before any code uses it: CSV rows, and JSON read from a file.
5. **The model checks the shape. Our own rules check the meaning.** A rule like "only @example.com"
   or "not after the run date" lives in our own rules, not hidden in the model.
6. **The key and the address come from the environment**, never written in the code. Sending works
   only against localhost: the guard in `sending.py` must stay in front of every request.
7. **No real email addresses.** Data and tests use `@example.com`; practice sends use `@resend.dev`.
8. **Handle each status on purpose. Never retry a 4xx.** Retry only no connection, a 429 or a 5xx,
   at most 3 tries, and every send has an idempotency key.
9. **Send with a limit on how many at once.**
10. **No traceback for a user's mistake.** A missing file, wrong columns or a bad date gets one plain
    sentence and exit code 2. Every bad row is reported with its row.
11. **Use only what the author has learned so far** (AGENTS.md, How I learn). Anything new is named and agreed first.
12. **Never change an expected answer to make a test pass.** If a test's expected answer changed, the
    pull request must say who decided it and why.

## Then: what the checks show, but a person should still read

13. **Tests first.** Each new behavior has a test, with an answer the author chose.
14. **Every function has type hints**, and pyright is clean.
15. **The pull request shows its evidence**: the real output of pytest, pyright and `mailroom check`,
    and what could go wrong (Risk).
16. **Subject and preview length count what Python's `len()` counts.**
17. **Every command is listed** in the usage text that `uv run mailroom` prints, and in the README.

## How to comment

Quote the rule by its number, point at the file and line, and say what to change.
If nothing breaks a rule, say so and list the rules you checked.
