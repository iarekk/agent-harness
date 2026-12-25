# 0008: Accept the change as a user before ready

**Status:** Accepted. Amends the lifecycle in [0004](0004-follow-the-task-through-its-pull-request.md).

**Decision:** After a clean independent review and before `ready`, a separate acceptance role proves the brief's acceptance criteria the way a user would, using the project's `docs/UAT.md`. The lifecycle becomes `planned`, `in-progress`, `in-review`, `in-uat`, `ready`, `in-pr`, `merged`, with `abandoned` for dropped work; `in-review` no longer moves directly to `ready`.

A review reads the diff and tests; it can't tell whether the product does what the user asked when used. Entering `in-uat` marks a clean review and needs fresh evidence and a clean working tree, so acceptance runs on the committed snapshot, and `task list` shows where the task is. Gating `ready` on a recorded result alone was rejected because it hides acceptance inside `in-review`.

`task uat passed|failed|skipped` records the outcome in local state (`.harness/state/<id>/uat.json`) together with the evidence fingerprint and engine version, and refuses when the current project files differ from that fingerprint, including untracked files created during acceptance. `ready` requires a passed or skipped result whose fingerprint and engine match the current ones, and so does `in-pr` (amended in 0.11.1), so a commit after `ready` goes back through `in-progress`, review and acceptance. Tying the result to the fingerprint enforces "never edit product code to force a pass" without trusting the role, and makes the result go stale when code changes; resetting the result on return to `in-progress` was rejected as weaker. Task documents are outside the fingerprint, so recording the result in `HANDOFF.md` and committing it keeps it current.

Skipping is always allowed with a reason, and the skill, the reviewer, and the pull request description make a skip visible. Having the engine parse `docs/UAT.md` to decide whether a skip is legitimate was rejected as fragile. The human-readable account lives in the committed `HANDOFF.md` under `## User acceptance`; the machine outcome stays local in `uat.json`; artifacts go in the ignored `.harness/state/<id>/uat/`. A human acceptor is noted in the handoff rather than in a separate engine record.

The design is generic: `docs/UAT.md` says how the project's users use it (a library's examples, a CLI's commands, a service's endpoints, a UI's screens). `init` writes a starter that records acceptance as skipped until scenarios exist, and `upgrade` adds it when missing without overwriting one. The engine has no browser or HTTP tooling. Stable scenarios can be promoted into automated checks in `harness.json`.

The cost is a lifecycle change and extra steps when fixing PR feedback, bounded by rerunning only affected scenarios or skipping with a reason.
