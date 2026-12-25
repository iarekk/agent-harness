# Brief

## Goal and scope

- Budget: 90 minutes, unlimited tokens

Fix two verified engine bugs in `engine/harness.py`: `worktree clean` can remove a checkout that isn't the task's worktree, and `in-pr` accepts an acceptance result recorded for an older snapshot. Track: small; 9 acceptance criteria. Engine and plugin 0.11.0 -> 0.11.1 (patch): the engine is brought in line with what ADR 0008 and the cleanup docs already intend, with no new commands, flags or record fields.

Verified facts (main at d7d22e1):
- `worktree_clean` checks only that the expected path `<repo>.worktrees/<id>` is a directory, isn't the current checkout, and is clean, then runs `git worktree remove` and `retire`. `worktree_remove` additionally requires `rev-parse --show-toplevel` at the path to equal the path and `require_task_branch` to pass.
- `task_status` checks `uat.json` (outcome `passed` or `skipped`, `engine == VERSION`, current fingerprint) only for `in-uat -> ready`. At `ready`, committing a product change and running `verify --task` lets the task reach `in-pr` with acceptance recorded for the old fingerprint.
- From `ready`, the only way to fresh acceptance is `in-progress -> in-review -> in-uat -> task uat -> ready`, because `task uat` runs only in `in-uat`.

In scope:
- **Ownership check in `worktree clean`.** Before removing a path, require that its Git toplevel is the path itself and its current branch is the task's recorded branch. Otherwise print `Skipped <id>: <path> is not the task worktree on <branch>`, keep that task's worktree, local branch and state (no `retire`), and continue with the next task. The check must not raise: a non-Git directory, a detached HEAD, or a checkout of another repository must not stop other tasks from being cleaned. When the path doesn't exist, `retire` runs as before.
- **Acceptance gate on `in-pr`.** One shared helper used for `in-uat -> ready` and `ready -> in-pr`, refusing when `uat.json` is missing, the outcome isn't `passed` or `skipped`, `engine != VERSION`, or the fingerprint isn't current. From `in-uat` the messages stay as they are. From `ready` the message says the acceptance result is missing or stale, that `task uat` runs only in `in-uat`, and to return to `in-progress` and repeat verification, review and acceptance.
- Tests in `tests/test_engine.py`.
- Docs: `docs/ARCHITECTURE.md` (lifecycle and gates paragraph, cleanup sentence); a one-sentence amendment to ADR 0008 that `in-pr` needs the same current result; the managed `GUIDANCE` block says "`ready` and `in-pr` need a current passed or skipped result".
- Version bump in `engine/harness.py` and `plugin.json`.

Out of scope:
- Changing `NEXT_STATUS` (for example `ready -> in-uat`).
- Changing `worktree remove`, `retire`, `task uat`, `task show`'s acceptance report, or what the fingerprint covers.
- Cleaning branches or directories that don't belong to any task.
- A new ADR or `docs/UAT.md` scenario. Skills and agents were checked and don't state the inaccurate gate; if review finds one that does, fix it here.

## Acceptance criteria

1. **Foreign checkout left alone.** An `abandoned` task whose expected worktree path holds a clean checkout of the same repository on a different branch: `worktree clean` exits 0, prints `Skipped <id>: … is not the task worktree on <branch>`, leaves the directory in place on the same branch, and keeps the task's local branch and `.harness/state/<id>/`.
2. **Other non-matching paths.** A plain non-Git directory and a detached-HEAD checkout at that path are also skipped and left untouched, with branch and state kept. In the same run, another finished task with a real, clean worktree on its branch is still removed and retired.
3. **Existing cleanup unchanged.** A finished task's own clean worktree on its branch is removed with its branch and state; a dirty one is skipped; a task with no worktree directory is retired. `test_worktree_cleanup_keeps_active_work_and_retires_finished_tasks` passes unchanged.
4. **Re-verification alone doesn't reach `in-pr`.** A task at `ready` with acceptance passed, then a committed product change and `verify --task`: `task status in-pr` exits 2 with a message that says the acceptance result is stale and names returning to `in-progress` and repeating verification, review and acceptance. The status stays `ready` and `history` is unchanged.
5. **Fresh acceptance unblocks `in-pr`.** From criterion 4's state, `in-progress`, `in-review`, `in-uat`, `task uat passed`, `ready` lets the task reach `in-pr`.
6. **Other bad results refused at `in-pr`** with the same `in-progress` guidance: `uat.json` deleted, `uat.json` with a different `engine`, and outcome `failed`.
7. **Task documents don't block `in-pr`.** Committing only the task's own `.harness/tasks/<id>/*.md` at `ready` doesn't stop `ready -> in-pr`. `in-uat -> ready` is unchanged: `test_acceptance_stage_gates_ready` and `test_skipped_acceptance_allows_ready` pass unchanged.
8. **Docs match the code.** `docs/ARCHITECTURE.md` says both `in-uat -> ready` and `ready -> in-pr` need a current passed or skipped result and how to get fresh acceptance from `ready`, and that `worktree clean` removes only the task's own worktree on its recorded branch, otherwise skipping the task and keeping its branch and state. ADR 0008 and the managed `GUIDANCE` block say `ready` and `in-pr` need a current result.
9. **Tests and version.** `python3 -m unittest discover -s tests` passes on Python 3.10 and the current 3.x. `version check` reports `0.11.0 -> 0.11.1 (patch)`. Scenario 1 in `docs/UAT.md` still passes in a throwaway project.

## Risk and approvals

None.

## Design and rollout

- **A path that fails the ownership check skips the whole task** (no removal, no `retire`). Why: cleanup must never lose anything it can't prove belongs to the task, and the message says what to fix. Rejected: removing nothing but still retiring, which can delete the task's branch while an unknown checkout sits at its path; raising, which would stop cleanup of unrelated tasks.
- **One shared acceptance helper for `ready` and `in-pr`**, with a hint that depends on the source status, so the two gates can't drift apart again. Rejected: duplicating the block; reusing `task show`'s acceptance report, which resolves the tree differently from the gate.
- **Fresh acceptance from `ready` goes back through `in-progress`.** Why: a new commit after `ready` should be reviewed again. Rejected: adding `ready -> in-uat`, which skips that review and changes the workflow contract in ADR 0008.
- **ADR 0008 and the managed guidance block are amended** so they describe the real gate. Cost: adopters' `doctor` reports the managed block outdated until they run `upgrade`, as with any engine bump that touches it.
- **Acceptance:** run `docs/UAT.md` scenario 1 as a regression (it ends at `in-pr`); the new edge cases are covered by unit tests.
- **Patch bump** to 0.11.1: the change makes the engine follow its documented intent and adds no surface. Adopters get it through `upgrade`, which refuses while tasks are active; evidence and acceptance are bound to the engine version, so no migration is needed.
