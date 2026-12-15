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
| 2: is 21 Oct 2026 in "the last 30 days" on 20 Nov 2026? | Yes. 20 Nov minus 30 days is exactly 21 Oct, so the edge day is included | | |
| 2: new subscribers on 20 Nov 2026 (by hand) | 7 | | |
| 2: first Monday of December 2026 | 7 December 2026 | | |
| 2: first Monday of January 2027 | 4 January 2027 | | |
| 2: run checks.py with placeholder functions | Step 1 checks still pass; stops on the first Step 2 check (is_new for 21 Oct) with an AssertionError and that check's message; no "All checks passed!" | Exactly that: `AssertionError: expected 21 Oct to count as new on 20 Nov (the edge is included)` on line 18 | |
| 2: run checks.py with real date code | All checks pass and it prints "All checks passed!" (21 Oct is a 30-day gap, included; count_new gives 7; first_monday gives 7 Dec 2026 and 4 Jan 2027) | `All checks passed!` | Dates from text with fromisoformat; gap.days for day counts; edges must be decided; timedelta + weekday to find the first Monday; pass the run date in so checks never change |
| 3: Jonas joined 2026-02-30. Will it crash? | Yes. Python can't turn 2026-02-30 into a real date, so it stops instead of giving a wrong count | Crashed with a traceback, exit code 1. No count printed | A bad date stops the program; it does not quietly give a wrong number |
| 3: last line of the error | `ValueError: day is out of range for month` | Exactly that | The last line names the kind of error and why |
| 3: which of my functions the error names | The one that calls fromisoformat on the join date; I think is_new, called from count_new | It named count_new, line 37: `joined_on = date.fromisoformat(parts[4])`. is_new never ran | Read tracebacks bottom-up. count_new turns text into a date; is_new only gets a finished date. The fix was the data, restored from git, not the code |
| 3: restore Jonas's date from git, run checks.py | | Jonas back to 2026-10-15; `All checks passed!` | |
| 4: how many tests after moving checks.py to pytest (one per behavior)? | 8 tests, one for each assert now (4 from Step 1, 4 from Step 2) | pytest collected 8 items, one test per old assert | One behavior per test; the test name says what it checks, so no message is needed |
| 4: what `uv run pytest` prints when all pass | A green line at the end like "8 passed in 0.02s" | `8 passed in 0.01s`, plus a PASSED line for every test (with -v) | pytest reports every test, not just the first failure |
| 4: change the total test from 24 to 25. What does pytest show? | 7 pass, 1 fails (the total test). pytest keeps running the others and ends with "1 failed, 7 passed". The failure shows AssertionError with `assert 24 == 25` | Exactly that: `F.......`, `AssertionError: assert 24 == 25`, `where 24 = count_subscribers(...)`, `1 failed, 7 passed`. Put 24 back: `8 passed` | pytest shows the real value and where it came from, and still runs every other test. checks.py would have stopped at the first line |
| 5: case 1, `Subject: ` (empty) | One problem: subject is empty | | |
| 5: case 2, "Steep Club: five autumn teas to try this November!" (50) | Empty list, ok | | |
| 5: case 3, "Steep Club: five autumn teas to try this November!!" (51) | One problem: subject is longer than 50 characters | | |
| 5: case 4, no Subject line at all | One problem: subject line is missing | | |
| 5: case 5, "The Steep Club opens Monday" (27, the real issue-01 subject) | Empty list, ok | | |
| 5: case 6, "Founding members of The Steep Club get their very first tea box free" (68) | One problem: subject is longer than 50 characters | | |
| 5: run the 6 new tests with placeholder check_subject (gives back None) | 8 old pass, 6 new fail: "6 failed, 8 passed". None is not [] or a list with a problem, so even the ok subjects fail | Exactly that: `6 failed, 8 passed`. Each failure shows `assert None == [...]` | |
| 5: run tests with the real check_subject | All 14 pass, "14 passed". Empty gives subject is empty, 50 and 27 give [], 51 and 68 give longer than 50, no Subject line falls out of the loop and gives subject line is missing | Exactly that: `14 passed in 0.01s`. No expected answer changed after the code was written | Tests first: my answers came first and the code had to match them |
| 5 Investigate: if check_subject always gave back [], which tests pass? | Only 2: the 50-character one and the real issue-01 subject, because they expect []. The other 4 expect a problem and fail | (answered by reasoning, matches the guide's check) | A test that expects [] can't catch a check that does nothing |
| 5 Investigate: what does green prove? | The code gives my chosen answers for these 6 cases. Not that it's right for every subject, or that my answers or the rule are right | | Green means "matches my answers", not "correct" |
| 5 Investigate: how many places hold 50? | 7: 3 in the code (comment, `len(subject) > 50`, message) and 4 in the tests (comment, test name, message in 2 tests) | grep found exactly 7. Only `len(subject) > 50` makes the decision | If the rule changes, many places change |
| 5 Modify: Preview first, Subject on line 2 | Expected: one problem, subject is not the first line. I think the code gets this wrong: it looks at every line, finds the subject, gives back [] | I was right: it failed. `assert [] == ['subject is not the first line']`. `1 failed, 15 passed` | Looking at every line means the code never checks where the subject is |
| 5 Modify: lowercase `subject:` as the first line | Expected: one problem, subject line is missing. I think the code gets this right: startswith("Subject:") is case sensitive | I was right: it passed | startswith is case sensitive, so "subject:" is not "Subject:" |
| 5 Modify: add `if line != lines[0]` so the subject must be the first line | All 16 pass, "16 passed". The line-2 subject now gives subject is not the first line; the others still pass because their Subject line is first or missing | Exactly that: `16 passed in 0.01s`. No expected answer changed | A failing test showed a gap in the code; the fix was the code, not the answer |
| 6: case 1, issues/issue-01.md as it is | No problems: [] | | |
| 6: case 2, preview of exactly 90 characters | [] ok | | |
| 6: case 3, preview of 91 characters | One problem: preview is longer than 90 characters | | |
| 6: case 4, no Preview line as the second line | One problem: preview line is missing | | |
| 6: case 5, body says "Hi there," with no {{first_name}} | One problem: greeting has no {{first_name}} | | |
| 6: case 6, two links (an http:// link still counts) | One problem: there must be exactly one link | | |
| 6: case 7, no link at all | One problem: there must be exactly one link | | |
| 6: case 8, no footer and no greeting | Two problems: greeting has no {{first_name}}, footer is missing | | |
| 6: case 9, "You're getting this because" but no Unsubscribe line | One problem: footer is missing | | |
| 6: run the 9 new tests with placeholder check_issue (gives back None) | 16 old pass, 9 new fail: "9 failed, 16 passed", because None is not a list | Exactly that: `9 failed, 16 passed`. Each failure shows `assert None == [...]` | |
| 6: run tests with the real checks | "25 passed" | Exactly that: `25 passed in 0.02s`. No expected answer changed | |
| 6: `uv run mailroom check issues/issue-01.md` | Says the issue has no problems, like "no problems found", and exits with 0 | It printed `OK` and exited with 0. Right idea, different words: the guide asks for OK | |
| 6 Investigate: what counts as a link for Claude? | | Any text with `](http` in it. Counts: `[text](https://...)`, `[text](http://...)`, and also an image `![alt](https://...)`. Does not count: `{{unsubscribe_url}}`, a bare `https://...` in a sentence, `](mailto:...)`, or `](HTTPS://...)` in capitals | The check looks for a piece of text, not a real link. Edge cases are mine to decide |
| 6 Investigate: what did Claude assume that I never told it? | | No sign-off check at all (rule 5 says sign-off, then footer). {{first_name}} can be anywhere, not only in a "Hi" line. Preview must be exactly line 2 with a capital P; its length is the text after the label, spaces trimmed (like my subject decision). The footer line needs a straight apostrophe in "You're"; a curly one fails. Link text is not checked, so `[](https://...)` passes. A missing file crashes with a traceback. Problems come out in rule order | Every check holds choices I never made. Mine to keep or change with a new case |
| 6: case 10, issue-01 without the "Steep well," line | One problem: sign-off is missing | | |
| 6: run tests before the sign-off check | "1 failed, 25 passed": only the new sign-off test fails | Exactly that: `1 failed, 25 passed`, `assert [] == ['sign-off is missing']` | |
| 6: run tests with the sign-off check (a line ending in a comma, not starting with "Hi") | | `26 passed in 0.02s` | |
| 6 Modify: 91-character preview, with line numbers | line 2: preview is longer than 90 characters | | |
| 6 Modify: two links, with line numbers | The line of the second link, because that is the extra one: line 12 | | |
| 6 Modify: something missing (greeting, sign-off, footer) | No line number, just the message, because there is no line to point to | | |
| 6 Modify: run tests with placeholder check_issue_with_lines | "3 failed, 26 passed": the 3 line-number tests fail because the placeholder gives back None | Exactly that: `3 failed, 26 passed` | |
| 6 Modify: run tests with the real line numbers | "29 passed" | Exactly that: `29 passed in 0.02s`. No expected answer changed | |
| 6 Modify: `mailroom check` on a 91-character preview and no greeting | Two lines and exit 1: `line 2: preview is longer than 90 characters` / `greeting has no {{first_name}}` | Exactly that, exit code 1. issue-01 still prints `OK`, exit code 0 | A missing thing has no line to point to, so it gets no number |
| 6 Check review: case 11, "Hi there," at the top and "Thanks, {{first_name}}!" at the end | One problem: greeting has no {{first_name}} (it must be on the greeting line) | | |
| 6 Check review: run tests before the greeting fix | "1 failed, 29 passed": case 11 fails with `assert [] == ['greeting has no {{first_name}}']`, because the check finds the name at the end | Exactly that: `1 failed, 29 passed`, `assert [] == ['greeting ha...first_name}}']` | |
| 6 Check review: run tests after the fix (name must be on the first "Hi" line) | "30 passed" | Exactly that: `30 passed in 0.02s`. No expected answer changed. issue-01 still prints `OK` | A fresh review found a gap the tests missed; a new case showed it, then the code was fixed |
| 7: subject `👍🏽 Thanks for joining`, how many characters does a reader see? | 20: the emoji is 1, then a space and "Thanks for joining" (18) | | |
| 7: what does Python's `len()` give back for it? | 21, because the thumbs-up with a skin tone is 2 code points stuck together | Exactly that: `21`. The emoji is U+1F44D (thumbs up) then U+1F3FD (skin tone). As UTF-8 bytes it is 27 | A reader and Python can count the same text differently |
| 7: my decision | Count length as what `len()` counts: simple, it is what the code does now, and a little strict is safe | | |
| 7: case 12, subject "👍🏽 Thanks for joining The Steep Club, box is on us!" (len() 51, a reader sees 50) | One problem: subject is longer than 50 characters | | |
| 7: run tests with the emoji test, no code change | It passes, because the code already uses len() and gets 51, over 50. "31 passed" | Exactly that: `31 passed in 0.02s` | The code already matched my decision; the test now proves it |
| 7 Investigate: would the emoji test pass if check_subject always gave back []? | No, it would fail: my test expects the 51-character subject to be rejected, and [] does not match | (answered by reasoning) | A test that expects a problem catches a check that does nothing |
| 7 Modify: case 13, issue-01 with `Preview:` and nothing after it | One problem: preview is empty | | |
| 7 Modify: run tests before the fix | The new test fails because the code doesn't check for an empty preview yet. "1 failed, 31 passed" | Exactly that: `1 failed, 31 passed`, `assert [] == ['preview is empty']` | |
| 7 Modify: run tests after the empty-preview fix | (not filled in yet: Mevrick was away) | `32 passed in 0.02s`. No expected answer changed. issue-01 still prints `OK` | |
| 8: which tests break when the code moves, and why? | (Claude's answer, Mevrick to review) All 32 break at once, before any test runs: the test file says `from mailroom import check_issue, ...`, and once the functions move out of `__init__.py` into their own modules, Python can't find those names in `mailroom`. Fixing only the import line brings all 32 back | | |
| 8: run tests after the move, before changing the test imports | | `1 error in 0.04s`: `ImportError: cannot import name 'count_subscribers' from 'mailroom'`. No test ran at all, so all 32 were stuck behind one import line | |
| 8: run tests after changing only the import lines | | `32 passed in 0.02s`. `mailroom subscribers`, `mailroom check issues/issue-01.md` and plain `mailroom` print exactly the same as before the move (compared with diff). Only commands.py has print( | Moving code changes where Python looks for it, not what it does |
| 8 Investigate: how does an import find checks.py now? | | `from mailroom.checks import check_issue` means: find the package folder `mailroom` (uv installed src/mailroom for us), then the file `checks.py` inside it, then the name `check_issue` in that file | A dot in an import is a folder step |
| 8 Investigate: what is `__init__.py` for? | | It marks `src/mailroom` as a package, and it runs first when anything imports `mailroom`. Ours now holds only a comment. Before the move, all the code lived in it, which is why `from mailroom import ...` used to work | |
| 8 Investigate: which module prints? | | Only commands.py. The checks give back lists and the counts give back numbers; commands.py decides what to print and the exit code | Code that gives back answers is easy to test; printing is kept in one place |
| 8 Modify: move first_monday into its own module, send_date.py | (no prediction written before this run: Claude ran it first. Mevrick to review) | Before fixing the test import: `1 error`, `ImportError: cannot import name 'first_monday' from 'mailroom.subscribers'`. After changing only that import line: `32 passed`, and the commands print exactly the same as before | Same lesson as the big move: the import is the only thing that knows where code lives |
| 9: run date passed as the text "2026-11-20". Crash, or a wrong answer? Which is worse? | (Claude's answer, Mevrick to review) A crash: `run_date - joined_on` takes text away from a date, and Python can't do that, so a TypeError. A wrong answer is worse, because a crash tells you right away, and a wrong answer quietly sends to the wrong people | | |
| 9: run the text-date test | | `1 failed, 32 passed`. `TypeError: unsupported operand type(s) for -: 'str' and 'datetime.date'` at `gap = run_date - joined_on` in subscribers.py | Python only finds the mistake when that line runs |
| 9: add type hints to every function, run pyright | | `1 error`: test_mailroom.py line 212, `Argument of type "Literal['2026-11-20']" cannot be assigned to parameter "run_date" of type "date" in function "is_new"`. It named the text-for-a-date mistake without running anything | |
| 9: fix the call, not the hint (the test now passes `date(2026, 11, 20)`; the expected answer True did not change) | | pyright `0 errors, 0 warnings, 0 informations`; pytest `33 passed`. Every test function also got `-> None` | |
| 9 Investigate: say `list[str]` in words | | "a list, and every item in it is text". check_subject gives back a list of problem messages, each one a str | |
| 9 Investigate: what did pyright catch that the tests did not, and the other way round? | | pyright caught the text date before anything ran, and it checks every line, even ones no test runs. The tests catch wrong answers with the right types: if `> 50` were `> 60`, pyright is happy (still an int compared to an int) but the 51-character test fails | Types catch the wrong kind of thing; tests catch the wrong answer |
| 9 Modify: in a copy of checks.py, check_link gives back `1` where `list[str]` is promised. What will pyright say? | (Claude's answer, Mevrick to review) One error on the `return 1` line: something like `"Literal[1]" is not assignable to return type "list[str]"` | `1 error`: line 56, `Type "Literal[1]" is not assignable to return type "list[str]"`. The real checks.py was not touched | A promise in the hint is checked against every return |
| 10: what will `print(subscriber)` show for Ayesha? | (Claude's answer, Mevrick to review) With a plain class: something like `<mailroom.subscribers.Subscriber object at 0x10...>`, which tells you nothing. With @dataclass: `Subscriber(first_name='Ayesha', last_name='Khan', email='ayesha.khan@example.com', group='tea-curious', joined_on=datetime.date(2026, 9, 14), consent='waitlist form')` | | |
| 10: guide's case, issues/issue-01.md has one link | `["https://kettlebird.example/steep-club"]` | | |
| 10: guide's case, personalize("Ayesha") | "Hi Ayesha," where {{first_name}} was, and {{unsubscribe_url}} left as it is | | |
| 10: run the two new tests before Issue exists | | `1 error`: `ImportError: cannot import name 'Issue' from 'mailroom.issue'`. The import line stops every test | |
