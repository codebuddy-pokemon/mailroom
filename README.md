<p align="center">
  <img src="docs/images/banner.svg" alt="Mailroom: check, plan and send Kettlebird Tea's Steep Club newsletter" width="100%">
</p>

<p align="center">
  <b>A command-line tool for one newsletter: Kettlebird Tea's Steep Club.</b><br>
  It reads the subscriber list, checks each issue against the email rules, shows you exactly what would go out,
  and sends it to a practice mail server.
</p>

---

## Contents

- [What it does](#what-it-does)
- [How an issue goes out](#how-an-issue-goes-out)
- [Getting started](#getting-started)
- [Commands](#commands)
- [Running the tests](#running-the-tests)
- [How changes are shipped](#how-changes-are-shipped)
- [Releases and installing](#releases-and-installing)
- [Mailroom in the Email Studio](#mailroom-in-the-email-studio)
- [Project layout](#project-layout)
- [Safety rules](#safety-rules)
- [How this project was built](#how-this-project-was-built)

## What it does

| | Feature | Command |
|---|---|---|
| 👥 | **Counts subscribers**, in total and per group | `mailroom subscribers` |
| ✅ | **Checks an issue** against the 6 email rules, with the line of each problem | `mailroom check` |
| 📥 | **Imports new sign-ups** through a data model, plus our own rules, with every bad row reported | `mailroom import` |
| 👀 | **Dry run**: writes the whole send as `outbox/plan.json` before anything goes out | `mailroom send --dry-run` |
| ✉️ | **Sends** to the practice server, one by one or several at once, with retries and idempotency keys | `mailroom send`, `send-one` |
| 🔎 | **Looks up** a sent email's status | `mailroom email` |
| 📊 | **Reports** how many each group got after a send, and any failures | `mailroom report` |
| 🛡️ | **Guards** a Claude Code hook: refuses any send to an address outside the practice domains | `mailroom guard` |

### The email rules

Every issue must follow [docs/email-rules.md](docs/email-rules.md):

1. A `Subject:` line first, 50 characters or fewer (counted the way Python's `len()` counts, so 👍🏽 is 2)
2. A `Preview:` line second, not empty, 90 characters or fewer, and not a repeat of the subject
3. A greeting line with `{{first_name}}`
4. Exactly one link, written as `[Button text](https://...)`, and it must be https://
5. A sign-off, then the two-line footer with `Unsubscribe: {{unsubscribe_url}}`

## How an issue goes out

<p align="center">
  <img src="docs/images/flow.svg" alt="subscribers.csv and issue-01.md are checked, a plan is written to outbox/plan.json, then sent to the practice server" width="100%">
</p>

Nothing is sent until the issue passes every check. The subscriber list goes through the model first, the plan can be read
and re-checked, and every send is guarded twice: it only goes to `localhost`, and only to `@example.com` or `@resend.dev`.

## Getting started

You need [uv](https://docs.astral.sh/uv/) and Python 3.12 or newer.

```bash
git clone https://github.com/codebuddy-pokemon/mailroom.git
cd mailroom
uv sync
uv run mailroom
```

To send, start the practice mail server in a second terminal and wait for `http://localhost:4000`:

```bash
npx emulate@0.12.3 start --service resend
```

Mailroom reads two settings from the environment. The defaults point at the practice server:

| Variable | Default | What it is |
|---|---|---|
| `RESEND_API_URL` | `http://localhost:4000` | The mail server's address. Anything that is not localhost is refused. |
| `RESEND_API_KEY` | `re_practice` | The key, sent as a `Bearer` header. Keep a real one in `.env`, never in git. |

## Commands

```bash
uv run mailroom subscribers
```
```text
Total: 24
tea-curious: 8
gift-buyers: 8
daily-drinkers: 8
```

```bash
uv run mailroom check issues/issue-01.md
```
```text
OK
```
An issue with problems prints one line per problem, like `line 2: preview is longer than 90 characters` or
`line 10: the link must start with https://`, and exits with 1.

```bash
uv run mailroom import data/new-signups.csv --run-date 2026-11-20
```
```text
accepted: Maria Lopez
accepted: Ines Costa
row 3: Omar Farooq - email: value is not a valid email address: An email address must have an @-sign.
row 4: Lena Weber - consent: String should have at least 1 character
row 5: Kofi Mensah - group: Input should be 'tea-curious', 'gift-buyers' or 'daily-drinkers'
row 6: Hana Sato - joined_on: Input should be a valid date or datetime, invalid character in year
row 7: Sara Ali - email: not an @example.com address
row 8: Tom Lee - joined_on: after the run date
```
Add `--strict` to stop at the first problem.

```bash
uv run mailroom send issues/issue-01.md --dry-run --run-date 2026-12-07
uv run mailroom send --from-plan outbox/plan.json
```
```text
Plan written to outbox/plan.json: 24 emails. Nothing was sent.
Plan OK: outbox/plan.json
```

```bash
uv run mailroom send-one issues/issue-01.md --to delivered@resend.dev
uv run mailroom send issues/issue-01.md --run-date 2026-12-07 --latency 0.3 --at-once 5
```
```text
Status code: 200
Id: 387e5f99-7e0c-4afd-9b8b-5c0747ec679d
Status: delivered
Created: 2026-12-15T03:09:10.142Z
Sent 24 of 24 emails at most 5 at once in 1.7 seconds.
What happened to each email is in outbox/sent.json. See it with: uv run mailroom report
```

```bash
uv run mailroom report
```
```text
tea-curious: 8
gift-buyers: 8
daily-drinkers: 8
No failures.
```
Every send writes `outbox/sent.json` with each email's id, recipient and status. `report` reads it back and exits with 1 if any email failed.

```bash
echo '{"tool_name": "mcp__resend__send-email", "tool_input": {"to": "sara.ali@gmail.com"}}' | uv run mailroom guard
```
```text
Mailroom guard: refusing to send: sara.ali@gmail.com is not at @example.com or @resend.dev.
```
`guard` is for a Claude Code `PreToolUse` hook. It reads the tool call as JSON on standard input, checks every `to`, `cc` and `bcc` address of `send-email` and `send-batch-emails` with the same recipient rule `send` uses, and exits with 2 to block the call. Any other tool gets 0.

Add `--subscribers <csv file>` to `subscribers`, `send` or `report` to use another subscriber list.

### Exit codes

| Code | Meaning |
|---|---|
| `0` | Everything is fine |
| `1` | Problems were found, and all of them are printed |
| `2` | Stopped with one plain sentence: no file, wrong columns, a date that is not real, a refused send, or no server. For `guard`, 2 blocks the tool call |

## Running the tests

```bash
uv run pytest
uv run pyright
```

81 tests, written before the code, from expected answers chosen by hand. None of them need the mail server.
Every function has type hints, and pyright must be clean.

## How changes are shipped

Every change goes on a branch and arrives as a pull request. `main` is protected: nothing is merged until the checks pass.

| Who checks | What it checks |
|---|---|
| **The pull request template** ([.github/pull_request_template.md](.github/pull_request_template.md)) | What changed, why, the real output of pytest, pyright and `mailroom check` as evidence, and the risk |
| **GitHub Actions** ([.github/workflows/checks.yml](.github/workflows/checks.yml)) | `uv sync`, `uv run pytest`, `uv run pyright` and `mailroom check` on every issue, on every pull request. A red check blocks the merge |
| **Claude review** ([.github/workflows/claude-code-review.yml](.github/workflows/claude-code-review.yml)) | Reads [REVIEW.md](REVIEW.md) and comments on what no test can catch: a `print` outside `commands.py`, raw rows passed around, a missing test, missing evidence |
| **CODEOWNERS** ([.github/CODEOWNERS](.github/CODEOWNERS)) | The risky files (sending, the plan, the subscriber list, `data/`, `.github/`) have an owner who must approve. An issue's wording does not |

A bad merge is undone with a revert pull request, then the test that would have caught it is added. That happened
once: an issue with an `http://` link passed every check ([#12](https://github.com/codebuddy-pokemon/mailroom/pull/12)),
was reverted ([#13](https://github.com/codebuddy-pokemon/mailroom/pull/13)), and now the https rule stops it
([#14](https://github.com/codebuddy-pokemon/mailroom/pull/14)).

## Releases and installing

| Release | What it brought |
|---|---|
| [v1.0](https://github.com/codebuddy-pokemon/mailroom/releases/tag/v1.0) | Subscribers, checks, the dry run and plan, sending with retries and limits, and the report |
| [v1.0.1](https://github.com/codebuddy-pokemon/mailroom/releases/tag/v1.0.1) | Every link must be `https://` |
| [v1.1](https://github.com/codebuddy-pokemon/mailroom/releases/tag/v1.1) | `mailroom guard` for Claude Code hooks, and `--subscribers` |

Install a release as a command you can run from any folder:

```bash
uv tool install git+https://github.com/codebuddy-pokemon/mailroom@v1.1
mailroom check campaigns/my-campaign/emails/01-welcome.md
```

## Mailroom in the Email Studio

My Email Studio (a Claude Code project that writes campaigns) uses the installed Mailroom, so the fixed rules are
checked by code and Claude handles the judgment:

- A `PostToolUse` hook on `Write` and `Edit` runs `mailroom check` on every email saved under `campaigns/`. If it finds
  problems, they go back to Claude at once (exit 2), and Claude has to fix them or stop and ask.
- The studio's `PreToolUse` send-guard passes every Resend tool call to `mailroom guard`, so there is one copy of the
  recipient rule: practice mail goes only to `@example.com` and `@resend.dev`.

Even when told to keep a 56-character subject, Claude can't get past it: Mailroom reports
`line 1: subject is longer than 50 characters` the moment the file is saved.

## Project layout

```text
mailroom/
├── src/mailroom/
│   ├── commands.py      the commands, and the only module that prints
│   ├── subscribers.py   the Subscriber model, reading and importing the list, our own rules
│   ├── issue.py         the Issue class: subject, preview, body, links, personalize
│   ├── checks.py        the email rules, and each problem's line number
│   ├── plan.py          the send plan written to and read from JSON
│   ├── report.py        what was sent (outbox/sent.json), counted per group
│   ├── guard.py         the hook guard: reads a tool call, checks every recipient
│   ├── sending.py       talking to the mail server: guards, retry, idempotency, async
│   ├── sending_sdk.py   the same send with the vendor's SDK, kept to compare
│   └── send_date.py     the send date and the run date
├── tests/test_mailroom.py
├── data/                subscribers.csv, new-signups.csv
├── issues/              issue-01.md
├── docs/                email-rules.md, images
├── notes/predictions.md what I expected before each run, and what happened
├── .github/             checks and Claude review workflows, PR template, CODEOWNERS
├── REVIEW.md            what a reviewer checks
└── AGENTS.md            the project rules
```

## Safety rules

- 🔒 **Practice only.** Sending works only against `localhost`. The real service is refused before any request.
- 📮 **No real people.** Data and tests use `@example.com`. Practice sends use `@resend.dev`. Anything else is refused.
- 🗝️ **No secrets in git.** The key and the address come from the environment. `.env` and `outbox/` are in `.gitignore`.
- 🔁 **Safe retries.** Only no connection, 429 and 5xx are retried, at most 3 tries. A 4xx never is. Every send has an idempotency key, so a retry can't send twice.
- 🚦 **A limit on sending at once.** At most the number you choose with `--at-once`.
- 🛡️ **Guarded from Claude Code too.** `mailroom guard` blocks any send from a hook to an address outside the practice domains, and anything it can't read.

The full list is in [AGENTS.md](AGENTS.md).

## How this project was built

Mailroom is my project for the **Mailroom Lab**, a step-by-step guide that goes with
[The AI Agent Factory](https://agentfactory.panaversity.org), chapters 13 to 15. Each step started with my prediction
in [notes/predictions.md](notes/predictions.md), then tests with my expected answers, then the code. It was built with
[Claude Code](https://claude.com/claude-code).

Kettlebird Tea and the Steep Club are made up for the lab, and every address in this repository is a practice address.
