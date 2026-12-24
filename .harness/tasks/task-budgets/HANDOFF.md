# Handoff

## Changes and evidence

Changes (engine and plugin 0.9.0 -> 0.10.0, minor):

- `engine/harness.py`
  - `task.json` records a `history` of `{"status", "at"}` entries using `utc_iso`. `task new` writes `planned`. Each successful `task status` appends one entry. Refused transitions append nothing, because the append happens after every gate.
  - `task.json` records `budget: {"minutes", "tokens"}`. `task new` always writes it, with nulls when no flag is given.
  - `task new` accepts `--time-budget` and `--token-budget`. Each takes a positive integer or `unlimited`, and argparse rejects anything else with exit 2 before anything is written. `task new` writes the `- Budget:` brief line only when a flag is given.
  - New `task budget [id] [--time M] [--tokens N]`. It runs on the task branch only. An omitted flag keeps its current value, and giving neither flag is refused. It replaces the first `- Budget: ` line inside the first `## Goal and scope` section. If there is none, it inserts one after the heading with a blank line before it, and also after it when the next line isn't blank. It works on `\n`-split lines, so the rest of the brief stays byte for byte. It refuses when the heading is missing. All checks run before either file is written.
  - `task show` adds `budget` (normalised to nulls when absent), `elapsed_seconds` (sum over `in-progress`, `in-review` and `in-uat`; an open interval counts to now; negative intervals count as 0; `null` without `history`), and `over_time`, which appears only when `budget.minutes` is set. `over_time` is `null` when `elapsed_seconds` is `null`, for example an older record that got a budget before its next transition, so an unknown elapsed time isn't reported as within budget.
  - `read_task` still accepts records without `history` or `budget`. Malformed ones fail as `Invalid task record for <id>`: not a list or dict, unknown or unhashable status, an unparseable or timezone-naive time, a missing key, or a non-positive, non-int or bool budget. `risk_section` now takes the heading as a parameter, so the Goal section reuses it. No gate reads the budget.
- `plugin.json`: version 0.10.0.
- `tests/test_engine.py`: six new tests covering acceptance criteria 1-9. They cover:
  - new-task record, brief line and invalid flags
  - history order and refused transitions
  - the 3300-second example with 50, 60 and null budgets, a backwards clock, and an open interval of 120 seconds or more
  - `task budget` replace and insert, CRLF and U+2028 bytes left untouched, a `- Budget:` line under another heading left as is, and every refusal leaving both files unchanged
  - an over-budget task reaching `in-pr`, with a budget edit after `verify` keeping the evidence current
  - 0.9.0-style records and malformed records in `task list` and `task show`, including `"over_time": null` for a time budget on a record without history
- Docs:
  - `ARCHITECTURE.md`: a paragraph on history, budget and `task show`.
  - `ADOPTING.md`: an upgrade note for older records.
  - `CONCEPTS.md`: an optional `--time-budget` comment in the by-hand loop.
  - `UAT.md`: the scenario "Budget a task and watch its active time".

Evidence (after the review fix):

- `python3 -m unittest discover -s tests`: 48 tests OK on Python 3.15.
- **Python 3.10 not run locally:** no 3.10 interpreter is installed here, so CI's 3.10 leg is the first 3.10 run. The new code uses only APIs available in 3.10.
- `verify --task task-budgets`: `[test] PASS`, exit 0, after moving the task back to `in-progress` for the fix.
- `version check` from this worktree says "Only exempt paths changed" because the work isn't committed yet. In a throwaway clone with the diff committed, `version check --base origin/main` reported `Version 0.9.0 -> 0.10.0 (minor) since origin/main`. Re-check after the coordinator commits.
- The new `docs/UAT.md` scenario was run once by the implementer in a throwaway project, which is not the acceptance step. Results:
  - `--time-budget 0`: exit 2, nothing created.
  - The brief line was correct.
  - `elapsed_seconds`: 0 at first, then 62 with `over_time: true`.
  - `task budget --tokens 200000` rewrote the line, left exactly one `- Budget:` line, and printed the commit reminder.
  - `task budget` with no flags and with `--time abc`: exit 2.
  - The over-budget task reached `ready` with five history entries.
  - With `history` and `budget` removed, the older-record check reported `elapsed_seconds: null` and null budget values, and the next transition left exactly one history entry.

Remaining risks and notes:

- The format `- Budget: 1 minutes` uses "minutes" for 1 too. That follows the brief's fixed format, which keeps the line machine-checkable.
- `datetime.fromisoformat` accepts more forms on 3.11 and later, such as a trailing `Z`, than on 3.10. A hand-edited history time ending in `Z` would be valid on 3.11+ and invalid on 3.10. The engine only writes `+00:00`.
- If someone puts more than one `- Budget:` line in the Goal section by hand, `task budget` replaces only the first. The others are left as written.
- History accepts extra keys in an entry and in `budget`, so a future engine can add fields.
- `GUIDANCE`, skills and agents are unchanged, as the brief scopes them out.

## Review and disposition

- Review: no blocking findings. Requested fix, done: with a time budget but no history (`elapsed_seconds: null`), `task show` reports `"over_time": null` instead of `false`. There is a test for it, and `ARCHITECTURE.md` describes it.

## User acceptance

Passed. The lifecycle regression and "Budget a task and watch its active time" scenarios were run with the branch engine (0.10.0) in a throwaway project. `--time-budget 0` exits 2 and creates nothing. The brief gets `- Budget: 1 minutes, unlimited tokens` under `## Goal and scope`. `task show` reports elapsed 0 and `over_time` false, then 62 seconds and `over_time` true after a 61-second sleep. `task budget --tokens 200000` rewrites the single budget line and prints the commit reminder; no flags or `--time abc` exit 2. The over-budget task still reaches `ready` with a nondecreasing five-entry history. An older record without `history` or `budget` shows `elapsed_seconds: null` and a null budget, and starts its history at its next transition. `version check`: 0.9.0 -> 0.10.0 (minor). Python 3.10 is covered by the required CI matrix.

Pull request: https://github.com/iarekk/agent-harness/pull/13
