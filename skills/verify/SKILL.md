---
name: verify
description: Run project checks and refresh task evidence before moving a task to review, acceptance, ready, or a pull request.
---

Run the commands yourself; don't send the user to a terminal.
From the task worktree run `python3 .harness/harness.py verify --task` (it defaults to the current task branch; use `verify` for a baseline without task evidence).
Read the check outcomes.
Fix failures, not the gate, and rerun after changes.
When the checks pass and the user wants review, run `task status in-review`.
User acceptance is a separate stage after review (the `harness:uat` skill, driven by `docs/UAT.md`); its result is tied to this evidence's fingerprint, so rerunning acceptance is needed after any change that stales the evidence.
When `harness.json` configures `version`, run `version check` too; the gate on `ready` and `in-pr` applies it (see the `harness:task` skill).
Evidence lives in the primary checkout's `.harness/state/<id>/`; never hand-edit it.
Editing this task's `BRIEF.md` or `HANDOFF.md` doesn't make it stale; other changes, including other files under `.harness/tasks/`, do.

While a check runs, `task show` reports `progress`, and the `harness` skill's watchdog wakes every 120 s instead of 600 s to watch for stale progress or long quiet time under high load.
If a check times out (exit code 124, `timed out after`), rerun `verify --task` at most once; if it times out again, report the check's name, its elapsed time, quiet time and load from the timeout line, and that it wasn't retried again.
Never raise `timeout_seconds` or edit checks to get past a timeout.
No agent or check is stopped without the user's explicit agreement.
