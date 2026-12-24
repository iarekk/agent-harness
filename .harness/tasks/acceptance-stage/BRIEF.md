# Brief

## Goal and scope

After a clean independent review and before `ready`, a separate acceptance role proves the acceptance criteria the way a user would, using a project-owned `docs/UAT.md`. The result is recorded in the committed handoff and in local state, tied to the exact code tested, and gated by the engine. A project with no scenarios records a skip with a reason. Nothing is UI-specific: the project's document says how its users use it. Engine and plugin version 0.8.0 (minor).

In scope:
- **New status `in-uat`.** `in-review → {in-progress, in-uat, abandoned}` (direct `in-review → ready` removed); `in-uat → {in-progress, ready, abandoned}`. Entering `in-uat` needs fresh evidence and a clean working tree, so acceptance runs on the committed snapshot.
- **`task uat <passed|failed|skipped> [--reason "<text>"]`** (current task by branch, or `--task <id>`). Requires `in-uat`. Writes `.harness/state/<id>/uat.json` with `{outcome, reason, fingerprint, engine}`. Refuses if the current fingerprint differs from the evidence fingerprint (catches product edits made during acceptance). `skipped` and `failed` require `--reason`.
- **Gate:** `ready` requires `uat.json` with outcome `passed` or `skipped`, a fingerprint equal to the current one, and the current engine version. `task show` reports the acceptance outcome.
- **New role `agents/acceptance.agent.md`** (read, search, execute; no edit). Runs the scenarios in `docs/UAT.md` against the brief's acceptance criteria, reports pass or fail per criterion with what it observed, writes any artifacts (logs, screenshots, responses) under the ignored `.harness/state/<id>/uat/`, and never changes product code or tests.
- **New skill `skills/uat/SKILL.md`:** after a clean review, commit and move to `in-uat`; delegate to `harness:acceptance`; record the outcome in `HANDOFF.md` under `## User acceptance` and run `task uat`; on fail, return to `in-progress`; commit the handoff, then `ready`. For small PR fixes, rerun the affected scenarios or skip with a reason. The PR description's Verification section states the acceptance outcome.
- **Starter `docs/UAT.md`** written by `init` and added by `upgrade` when missing (never overwritten), so `doctor` keeps passing on upgraded projects. It starts as "No scenarios yet; acceptance is recorded as skipped", and explains how to grow it: sections for how to run the product as a user, scenarios (given / when / then with exact commands and expected observations), evidence to capture, and isolation per worktree (ports, data); examples by project type (library: run examples or doctests; CLI: invoke with sample inputs and compare output; service: start locally and call endpoints; UI: drive the interface, capture screenshots, check accessibility); when to add a scenario (when a user-visible capability ships) and when to promote a stable scenario into an automated check in `harness.json`.
- **This repository** gets its own `docs/UAT.md` with at least one real scenario (for example adopting the harness in a throwaway Git repository and taking a task through the lifecycle with the engine CLI).
- The handoff template gains a `## User acceptance` section.
- Workflow and status skills (`harness`, `task`, `pr`, `review`, `verify`), the managed `AGENTS.md` block, `ARCHITECTURE.md`, `CONCEPTS.md`, `ADOPTING.md`, and new ADR 0008 (amends 0004's lifecycle) describe the stage.

Out of scope: the engine parsing `UAT.md`; browser or HTTP tooling in the engine; a separate engine record for human sign-off (a human acceptor is noted in `HANDOFF.md`); time and token budgets; a watchdog.

Lifecycle commands for this task run with the primary checkout's engine, since the worktree's `.harness/harness.py` points at the changing engine. That engine (0.7.0) has no `in-uat`, so this task moves `in-review → ready` directly; record its acceptance by running this repository's new scenario and noting the result in the handoff.

## Acceptance criteria

1. `in-review → ready` reports that the transition isn't allowed.
2. Entering `in-uat` with uncommitted changes is refused.
3. `ready` from `in-uat` without `uat.json` is refused.
4. `task uat skipped` without `--reason` exits 2; with a reason, `ready` succeeds.
5. Changing a project file after `task uat passed` makes the acceptance result stale and `ready` refuses; an untracked file created during acceptance makes `task uat` refuse.
6. `task uat failed --reason …` blocks `ready`; `in-progress` is allowed.
7. `upgrade` on a project without `docs/UAT.md` creates it, leaves an existing one unchanged, and `doctor` passes.
8. `task show` reports the acceptance outcome.
9. Tests pass on 3.10 and 3.x; `version check` reports `0.7.0 -> 0.8.0 (minor)`.

## Risk and approvals

None.

## Design and rollout

- **A new `in-uat` status plus a gate on the recorded result.** Why: `task list` shows where the task is, and entering `in-uat` marks that the review was clean. Cost: a lifecycle change and extra steps when fixing PR feedback, bounded by skipping with a reason. Rejected: only a `ready` gate on the result, which hides acceptance inside `in-review`.
- **The acceptance result is tied to the evidence fingerprint.** Why: it enforces "never edit product code to force a pass" without trusting the role, and goes stale when code changes. Rejected: resetting the result on return to `in-progress`, which is weaker.
- **Skipping is always allowed with a reason; the skill, reviewer, and PR description make it visible.** Rejected: the engine parsing `UAT.md` to decide, which is fragile.
- **Records:** the human-readable account in the committed `HANDOFF.md`, the machine outcome in local `uat.json`, artifacts in the ignored `state/<id>/uat/`.
- **Generic by design:** the project's `docs/UAT.md` says how its users use it, starting empty and growing with the product.
- **Version 0.8.0** (minor) for engine and plugin.
