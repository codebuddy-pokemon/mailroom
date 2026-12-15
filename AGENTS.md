# Mailroom

Mailroom is a command-line tool for one newsletter: **Kettlebird Tea's Steep Club**.
It reads the subscriber list, checks an issue before it goes out, and sends it to a
practice mail server.

## Project rules

- Use `uv` for everything: `uv run`, `uv add`, `uv run pytest`. Never call `pip` or `python` directly.
- Python 3.12 or newer.
- Never use a real email address. Use `@example.com` addresses in data and tests,
  and `@resend.dev` addresses for practice sends.
- Commit and push after every step.
- Subject and preview length count what Python's `len()` counts. An emoji with a
  skin tone counts as 2, even though a reader sees 1.
- One module per job. Only the commands module prints.
- Every function has type hints, and pyright must be clean (`uv run pyright`).
- Pass Subscriber and Issue objects around, never raw rows or raw text.
- Data from outside goes through the model before any code uses it.
- The model checks the shape. Our own rules check the meaning.
- Report every problem with its row. No traceback for a user's mistake.
- JSON read from a file is outside data: it goes through a model too.
- The key and the address come from the environment. Sending works only against localhost.
- Handle each status on purpose. Never retry a 4xx.
- Send with a limit on how many at once.
- Retry only what can succeed later, and every send has an idempotency key.
- Mailroom sends with httpx, not the resend SDK: with httpx I can see the status codes and
  errors myself and control the retries; the SDK hides that.
- Every change goes on a branch and arrives as a pull request.
- A pull request shows its evidence.
- The checks must pass before a merge.
- Reviewers read REVIEW.md.
- Undo a bad merge with a revert pull request, then add the test that would have caught it.

## How I learn

- I am new to Python. I have completed the Agent Factory programming fundamentals up to 15.10 (after the merge).
- Write code using only what I have learned so far.
- If you need something new, name it in one line and let me decide whether to use it.
- Before running new code, ask me to predict what it will do. I record predictions in
  `notes/predictions.md`.
- Show me the full error before changing anything.
- Behaviors first: I give the expected answers, you write them as pytest tests in `tests/`, show them failing, then write the code.
- I decide the test cases and their answers. Never change an expected answer to make a test pass.
