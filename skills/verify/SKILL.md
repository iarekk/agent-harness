---
name: verify
description: Run project checks and refresh task evidence before moving a task to review, acceptance, ready, or a pull request.
---

In every user-facing reply and handoff, lead with the result, finding, decision, or next action.
Omit greetings, canned thanks or apologies, generic praise, filler narration, and hedges that add no information.
Critique the work, not the person.
Distinguish verified from unverified, failed from not run, and known from approximate or unknown, and state what missing evidence prevents you from concluding.
Keep required questions, confirmations, formats, and content.

Run the commands yourself; don't send the user to a terminal.
For a baseline, use `python3 .harness/harness.py verify` without task evidence.
The coordinator (or manual task driver) owns the full task run; the implementer's focused checks are not passing task evidence.

## Full task verification

If project inputs changed after review or acceptance, return to `in-progress` and repeat verification at the review boundary, review under the applicable workflow (including the PR feedback rules), and user acceptance (`harness:uat`).
A new check pass alone does not renew review or acceptance on a changed snapshot.
For `in-uat` and `ready`, follow the binding and recovery in `harness:uat`; do not fix an evidence refusal by verifying and advancing directly.
Apply the recovery check below before trying any evidence-dependent transition, even if passing evidence already exists.

1. When moving a task forward, attempt the intended legal `task status` transition from the task worktree, such as `task status in-review` from `in-progress`.
   A successful gate reuses current passing evidence without another full run.
   Neither `task show`, a handoff claim, nor the existence of `evidence.json` proves verification freshness.
2. If the gate refuses because it needs current passing evidence, follow the timeout policy below, run `python3 .harness/harness.py verify --task` from the task worktree (it defaults to the current task branch), and retry the transition only on a pass.
   For other gate failures, handle the reported cause rather than rerunning checks blindly.
   Fix check failures, not the gate.

If invoked to run checks for a task rather than advance it, or doing the required fresh PR-head check for a project with no CI, run `verify --task` without the reuse step, still observing the timeout policy.
When `harness.json` configures `version`, run `version check` too; the gate on `ready` and `in-pr` applies it (see the `harness:task` skill).
Evidence lives in the primary checkout's `.harness/state/<id>/`; never hand-edit it.
Committing unchanged inputs or editing only this task's own Markdown documents doesn't stale evidence; changes to verified project inputs, including check configuration and other tasks' documents, do.

## Full-run log and timeout policy

While a check runs, `task show` reports `progress`, and the `harness` skill's watchdog wakes every 120 s instead of 600 s to watch for stale progress or long quiet time under high load.
Before any `verify --task` run, including a no-CI PR-head check, consult `verification-retry.md` and its retained logs under the ignored `state` path printed by `task show`, plus any prior timeout reports in `HANDOFF.md`.
Don't start another run until the previous process is known to have ended; stale progress alone does not prove it ended.
Before launching each run, persist a new entry with a pending outcome, the planned log file, whether it is an initial attempt or a retry, and enough about the snapshot to identify changes to verified inputs across a handoff.
Do not launch if you cannot save the entry or retain the log.
Capture both stdout and stderr as they arrive in a fresh local log (separate streams or combined), and stream or follow the output while the run is active rather than waiting for completion to save it.
Record `verify`'s actual exit status when known, not that of a log copier, and save the attempt's evidence fingerprint if present before another run can overwrite it.
Only record a confirmed pass when the verifier itself exited zero.
The launch note and logs are for the drivers, not the engine; don't edit `evidence.json` or `task.json`.

**Recovery check:** Before any evidence-dependent transition, recording acceptance, or requesting a merge, reconcile pending entries for the relevant snapshot.
Don't advance while an initial attempt or a spent retry has no confirmed outcome.
A passing `evidence.json` alone doesn't resolve a pending run, since the engine can write it before the caller captures the exit status.
If the process has ended and you can recover its exit status, record it and apply the policy below; otherwise treat the outcome as unknown.

Use the retained output as well as evidence to detect a timeout (`timed out after`, check exit code 124); a later interruption can leave no final engine result.
If an initial attempt is unfinished or its outcome cannot be established, treat it as potentially timed out.
The next run after a timeout or unknown outcome on those inputs counts as the retry, even in another role or session; allow it automatically only if the allowance is still unspent.
Persist **retry spent** in the retry's launch entry before starting the command and retain that marker when updating its outcome.
A pending entry, an interruption, a non-timeout failure, or a second timeout is still a spent retry without a confirmed pass.
Stop without advancing or running again on that snapshot unless the user explicitly directs another run after the stop or you establish an actual change to verified project inputs.
If you cannot show the inputs changed, treat them as unchanged; a role switch, a commit of unchanged inputs, or a task-document edit does not reset the limit.
A confirmed pass resolves the stop but doesn't refund the automatic retry for that snapshot.
An explicit instruction to run again doesn't grant another automatic retry.

Report the check name, elapsed time, quiet time, and load when available from each timeout line and whether the retry passed, was interrupted, failed, or was not run again.
Report unknown outcomes as unknown; never copy raw logs or local paths into the public handoff.
Put sanitized diagnostics in `HANDOFF.md` when handing off or stopping, except during an active no-CI merge check, when all bookkeeping stays in the local note.
For a successful no-CI merge check, report retry diagnostics directly without changing the PR head; if the merge stops, record them in the handoff before preparing any subsequent PR-head check.
Never raise `timeout_seconds` or edit checks to get past a timeout.
No agent or check is stopped without the user's explicit agreement.
