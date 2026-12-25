# Brief

## Goal and scope

- Budget: 90 minutes, unlimited tokens

Avoid making implementers and coordinators run the same full project checks on an unchanged task.
An audit found 15 direct suite runs followed by `verify`, taking 854 seconds combined.
Record the change to the workflow in an ADR before changing role and skill instructions.
Keep the project's check configuration, runner behavior, evidence format and freshness gates, review, acceptance, and CI intact.
The runner source is changed only for the required synchronized minor release bump, `0.12.2` to `0.13.0`, since the default workflow changes without breaking the CLI, configuration or record format.

## Acceptance criteria

1. On a fresh coordinated task, including foreground and agent-switch fallbacks, the implementer runs relevant focused project checks and records exact commands, outcomes, and any skips in the handoff without running the full suite or writing task evidence.
   The coordinator then runs the configured checks with `verify --task` and enters `in-review` on a pass without a second full run.
2. A directly selected implementer defaults to the same focused handoff and identifies the next step for the coordinator or manual task driver.
   A fresh task cannot enter `in-review` on focused checks alone, and the standalone implementer runs full verification only if explicitly asked.
3. A later driver uses the engine's gate, not a handoff claim, to reuse current passing evidence.
   Committing unchanged verified inputs or changing only the task's own documents does not require a rerun.
   A change to verified project inputs, such as source or check configuration, requires a new full pass, and a changed accepted snapshot still needs new review and acceptance.
4. PR feedback uses the same division of work and verifies the updated snapshot before it can proceed.
   Required CI, approvals, and the fresh PR-head check for projects with no CI keep their existing behavior.
5. The full verification owner retries a timeout at most once per unchanged snapshot, including across role handoffs.
   If it times out again, report the check name, elapsed time, quiet time and load when available, and do not advance or automatically try again.
   Keep configured timeouts and watchdog behavior intact.
6. The ADR, workflow instructions and architecture agree, and the version gate accepts the synchronized minor bump.
   Existing tests and an isolated adopter exercise verify that the engine gates still work; review the prompt paths and document a live Copilot exercise for after merge and reload.

## Risk and approvals

None.

## Design and rollout

- The coordinator owns the authoritative full run at the review boundary; the implementer runs focused checks for quick feedback.
  Running the full suite in both roles wastes time, and moving the full run into the implementer's default loop delays the handoff.
- Standalone implementation follows the same default, with explicit opt-in to full verification.
  This preserves a manual path without making a second run the default when coordination resumes.
- Preserve existing evidence gates and use them to recognize a current pass.
  No new flags, result cache, check batching, or CI changes are needed.
- The full-run owner handles the existing timeout retry limit and hands off the result without resetting that limit.
  This preserves one chance to recover from a transient timeout without hiding repeated hangs.

## Design and rollout

Outline decisions, trade-offs, and migration if relevant.
