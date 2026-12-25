# 0010: Verify at the coordinator's review boundary

**Status:** Accepted.
Amends who retries a timed-out task check in [0009](0009-budgets-and-watchdog.md); the watchdog itself is unchanged.

**Decision:** The implementer runs relevant focused checks and records exact commands, outcomes, and skips in `HANDOFF.md`.
The coordinator owns the full configured `verify --task` run before entering `in-review`, including after fixes to a task with an open PR.
This division also applies to foreground and agent-switch fallbacks.
A directly selected implementer defaults to a focused handoff too and runs full verification only on explicit request; a manual task driver can own the full run instead.

Implementers and coordinators can otherwise run the same configured checks on unchanged inputs.
Running both by default duplicates work, and assigning the full run to the implementer by default delays the handoff without giving the coordinator a better review gate.
Focused results are useful feedback, not task evidence.

On resume, use the engine's actual `task status` transition for the intended next stage to establish that a passing result still applies; neither the handoff nor `task show` proves verification freshness.
Committing unchanged inputs or editing only the task's own documents doesn't invalidate a pass.
Capture the evidence's engine version and fingerprint when preparing the review patch and record that pair with the disposition in the handoff, including a justified small PR-fix exception.
Before acceptance, require a matching disposition and current passing evidence; a newly verified snapshot does not inherit an older review.
If either is missing, mismatched, or cannot be established, go back through the review boundary rather than re-verifying and going straight to acceptance.
No new flag, evidence cache, or engine record format is needed.

The full-run owner may retry a check timeout via `verify --task` once per unchanged snapshot.
Write a pending launch note in ignored task state before each full task run, retain observable stdout and stderr there, and record the verifier's own exit status when known.
If an initial run is unfinished or its outcome is unknown, treat it as potentially timed out: a timeout can occur before a later check is interrupted and the engine writes no final result.
Mark the one retry as spent before launch, so even an interruption or another kind of failure cannot reset the allowance.
After a spent retry without a confirmed pass, stop without advancing or running again unless the verified inputs change or the user explicitly directs another run.
A driver resolves pending attempts before advancing, since evidence can be written before the verifier's exit status is recorded.
Report timeout diagnostics in the handoff without using it as the retry ledger; local bookkeeping leaves the PR head clean during a no-CI merge check.
Do not work around the timeout by changing the checks or their limits.

Baseline `verify` remains available without task evidence, and CI and required approvals are unchanged.
Before any merge, require the clean recorded branch to match GitHub's current PR head and require current acceptance that matches both the review disposition and passing evidence.
A project with no CI checks still needs a fresh `verify --task` on that PR head, but the fresh pass cannot replace review or acceptance.
Match the validated head in the merge request; schedule or enqueue it only when the host guarantees that the validated head is still the one merged.
The trade-off is that a fresh task isn't ready for review at the implementer handoff; revisit this split if focused checks routinely miss issues that cause expensive rework at the review boundary.
