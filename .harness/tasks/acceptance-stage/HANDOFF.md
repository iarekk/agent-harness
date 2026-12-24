# Handoff

## Changes and evidence

Engine (`engine/harness.py`, 0.7.0 -> 0.8.0; `plugin.json` bumped to match):
- New status `in-uat`: `in-review -> {in-progress, in-uat, abandoned}` (direct `in-review -> ready` removed), `in-uat -> {in-progress, ready, abandoned}`. Entering `in-uat` needs fresh passing evidence and a clean working tree; the approval and version gates still run on `ready` and `in-pr` only. `in-uat` counts as active for `upgrade`.
- `task uat <passed|failed|skipped> [--reason] [--task]`: requires `in-uat`; `failed`/`skipped` need a nonblank `--reason` (exit 2 otherwise). Writes `.harness/state/<id>/uat.json` with `{outcome, reason, fingerprint, engine}`. Refuses when passing evidence doesn't match the current fingerprint, which catches committed, uncommitted, and untracked changes made during acceptance. Evidence checking is factored into `require_evidence`, shared with `task status`.
- `in-uat -> ready` requires `uat.json` with outcome `passed` or `skipped`, the current engine version, and a fingerprint equal to the current one. `task show` adds `"acceptance": {outcome, reason, current}` (or `null`).
- Starter `docs/UAT.md` in `STARTERS` (written by `init`; `doctor` checks it); `upgrade` adds it when missing and never overwrites it. The handoff template gains `## User acceptance`. The managed `AGENTS.md` block describes the stage.

Workflow: new `agents/acceptance.agent.md` (read, search, execute) and `skills/uat/SKILL.md`; `harness`, `task`, `pr`, `review`, `verify`, and `setup` skills and the reviewer role updated; `ARCHITECTURE.md`, `CONCEPTS.md`, `ADOPTING.md`, new ADR 0008, and ADR 0004's status note amended. This repository gets `docs/UAT.md` with two scenarios (adopt and drive a task through the lifecycle; upgrade an older adoption).

Tests (`tests/test_engine.py`): existing lifecycle tests go through `in-uat` via a new `accept` helper; new tests cover criteria 1-8 (`test_acceptance_stage_gates_ready`, `test_skipped_acceptance_allows_ready`, `test_upgrade_adds_a_missing_uat_document_and_keeps_an_existing_one`).

Evidence:
- `python3 -m unittest discover -s tests`: 37 tests OK (about 48s) on Python 3.15.
- `verify --task` with the primary checkout's 0.7.0 engine: `[test] PASS`, evidence recorded.
- `version check --base origin/main` in a throwaway clone with the uncommitted changes committed there: `Version 0.7.0 -> 0.8.0 (minor) since origin/main`. Rerun it on the real branch after the coordinator commits.
- Not run: Python 3.10 (no 3.10 interpreter available locally); CI covers it. No 3.11+ syntax or APIs were added.

Review follow-ups (no blocking findings; applied after the independent review):
- `doctor` reports a missing `docs/UAT.md` as advisory ("missing; upgrade adds it") while the vendored engine is outdated, as it does for `.harness/.gitignore`; with a current engine it still fails ("missing; run init"). Covered in the upgrade test.
- `skills/pr/SKILL.md` feedback loop reordered: fix, verify, review or note it isn't needed, update the brief and handoff, commit, `harness:uat` (ends at `ready`), push, `in-pr`; the PR's Verification section is updated when the acceptance outcome changes.
- The starter `docs/UAT.md` tells the reader to remove the "No scenarios yet" line when adding the first scenario.
- The `uat` skill passes the primary checkout's state path from `task show` to the acceptance role as the artifact folder.
- `README.md` mentions the acceptance stage and committing the handoff after acceptance.

Remaining risks:
- The `uat.json` gate applies to `in-uat -> ready` only, as the brief states. A task in `ready` that is edited and reverified without returning to `in-progress` can reach `in-pr` with a stale acceptance result; the skills always return to `in-progress` for changes.
- `task uat` reports any evidence mismatch as "Project inputs changed since verification", including evidence that went stale for other reasons (for example, a failing rerun of `verify`); the underlying engine message is appended.
- Skills and the acceptance role take effect only after merge and `/skills reload`; they were checked by reading, not by running them.

## Review and disposition

## User acceptance

This task moved `in-review -> ready` with the 0.7.0 engine (no `in-uat` there), so acceptance is recorded here rather than with `task uat`. Run by the implementer against the worktree engine, not by a separate acceptance role, before independent review; rerun after any fix.

- Adopt and lifecycle scenario (`docs/UAT.md`): passed. `init` wrote the starter `docs/UAT.md`; `doctor` exited 0; `in-review -> ready` reported `Not a valid transition`; `ready` from `in-uat` asked to record the acceptance result; `task uat skipped` without a reason exited 2; with a reason, `task show` reported `{"outcome": "skipped", "reason": "no scenarios", "current": true}`; the task reached `ready` and `in-pr`.
- Upgrade scenario: passed. `upgrade` printed `Added docs/UAT.md`, the managed block mentions `in-uat`, `doctor` exited 0, and a second `upgrade` left an edited `docs/UAT.md` unchanged.
- Artifacts: a terminal log in the task's ignored state folder.

Independent acceptance run (separate from the implementer, after the independent review): passed both `docs/UAT.md` scenarios and acceptance criteria 1-8 on Python 3.15. Python 3.10 is left to CI. The review follow-ups listed under Changes and evidence don't change the gates those scenarios exercise; the `doctor` change is covered by tests.

## Review disposition

- Independent review: no blocking findings; criteria 1-8 met in code and tests.
- Independent acceptance run (separate from the implementer, after review): both `docs/UAT.md` scenarios and criteria 1-8 passed.
- Non-blocking, fixed: `doctor` treats a missing `docs/UAT.md` as advisory while the engine is outdated; the PR feedback steps run fix, verify, review, document updates, commit, acceptance, push; the starter `docs/UAT.md` says to remove its placeholder line; the acceptance role is given the state path for artifacts; README and the managed `AGENTS.md` block mention acceptance and committing the handoff after it.
- Accepted as is: once a task is `ready`, the acceptance result isn't rechecked at `in-pr`; the skills send every change back through `in-progress`.

- Pull request: https://github.com/iarekk/agent-harness/pull/11
