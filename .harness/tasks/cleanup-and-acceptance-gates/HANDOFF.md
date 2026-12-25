# Handoff

## Changes and evidence

Engine and plugin 0.11.0 -> 0.11.1 (patch). No new commands, flags or record fields.

- **Ownership check in `worktree clean`** (criteria 1-3). New `owns_worktree` helper, called before the dirty check. A path is removed only when it is listed in this repository's `git worktree list`, its `rev-parse --show-toplevel` is the path itself, and `symbolic-ref HEAD` is the task's recorded branch. Otherwise cleanup prints `Skipped <id>: <path> is not the task worktree on <branch>` and moves on to the next task without calling `retire`, so the task's worktree, local branch and state are all kept. The helper runs its Git calls through `run_quiet` and never raises, so a non-Git directory, a detached HEAD or another repository can't stop the run. A missing path still goes straight to `retire`. `worktree remove` and `retire` are unchanged.
  - Decision beyond the brief's literal wording: the `git worktree list` membership condition. Without it, a separate repository at the path that happens to be on a branch with the task's name would pass both stated conditions, and `git worktree remove` would then raise and stop cleanup. That breaks the brief's requirement that "a checkout of another repository must not stop other tasks". The skip message is the same.
- **Acceptance gate on `in-pr`** (criteria 4-7). New `require_acceptance(root, ident, old)` is used for every transition in `NEEDS_GATES` (`ready`, `in-pr`), after the evidence check. From `in-uat`, the three existing messages are unchanged. From `ready`, any missing or stale result gives: `The acceptance result for <id> is missing or stale and task uat runs only in in-uat; return to in-progress and repeat verification, review and acceptance`. `NEXT_STATUS`, `task uat`, `task show` and the fingerprint are unchanged.
- **Docs** (criterion 8):
  - `docs/ARCHITECTURE.md`: the lifecycle and gates paragraph says both transitions need a current result and how to get fresh acceptance from `ready`. The cleanup sentence says `worktree clean` removes only the task's own clean worktree on its recorded branch and otherwise skips the task, keeping its branch and state.
  - ADR 0008: one amended sentence saying `in-pr` needs the same current result.
  - Managed `GUIDANCE` block: "`ready` and `in-pr` need a current passed or skipped result".
- **Tests** in `tests/test_engine.py`:
  - `test_worktree_cleanup_skips_checkouts_that_are_not_the_task_worktree`: an other-branch checkout, a plain directory, a detached HEAD and a separate repository on the task's branch name are each skipped with branch, state and contents kept. In the same run, a real finished worktree is removed and retired.
  - `test_acceptance_gates_in_pr`: `in-pr` is refused, with status and record bytes unchanged, for a deleted `uat.json`, a different `engine`, outcome `failed`, and a committed product change followed by `verify --task`. Going back through `in-progress`, `in-review`, `in-uat`, `task uat passed` and `ready` unblocks it. A committed `HANDOFF.md` edit at `ready` doesn't block `in-pr`.
  - Both new tests fail against the 0.11.0 engine and pass with this change. `test_worktree_cleanup_keeps_active_work_and_retires_finished_tasks`, `test_acceptance_stage_gates_ready` and `test_skipped_acceptance_allows_ready` are unchanged and pass.
- **Observed results** (criterion 9):
  - `python3 -m unittest discover -s tests`: 52 tests OK on Python 3.15 after the review follow-ups (51 before them). Python 3.10 isn't installed locally, so it was not run; the code uses no features newer than 3.9, and the CI matrix covers 3.10.
  - `verify --task cleanup-and-acceptance-gates` (0.11.0 engine): `[test] PASS`, exit 0, rerun after the follow-ups with the task back in `in-progress`.
  - `version check`: it reads committed `HEAD`, so it was run in a disposable clone with this diff committed there: `Version 0.11.0 -> 0.11.1 (patch)`.
  - `docs/UAT.md` scenario 1 in a throwaway project with this engine: every expected refusal appeared, and the task reached `ready` and `in-pr`. This was an implementer regression run, not the acceptance record.
- **Remaining risks:**
  - Adopters' `doctor` reports the managed block as outdated until they run `upgrade`, as the brief expects.
  - Python 3.10 wasn't run locally.

## Review and disposition

Independent review: no blocking findings. Disposition:

- The extra `git worktree list` membership condition in the ownership check is accepted.
- A symlinked expected worktree path is a pre-existing case and stays out of scope.
- Follow-ups made:
  - Added `test_worktree_cleanup_still_skips_a_dirty_task_worktree`. The task's own dirty worktree passes the ownership check, is still skipped as having uncommitted changes, and keeps its contents, branch and state.
  - `docs/ADOPTING.md`: acceptance is required before `ready` and `in-pr`. Added a 0.11.1 upgrade note: no migration; `doctor` reports the managed block outdated until `upgrade`.
  - `skills/task/SKILL.md` cleanup row: cleanup also skips a task whose expected path isn't its own worktree on its recorded branch, keeping its branch and state.

## User acceptance

Passed. Scenario 1 (adopt and take a task through the lifecycle) passes unchanged in a throwaway project with engine 0.11.1. Both fixes were run by hand there. `worktree clean` skipped an abandoned task whose worktree path held a clean checkout on another branch, and likewise a plain directory and a detached-HEAD checkout, printing "Skipped <id>: … is not the task worktree on <branch>" and keeping each directory, branch and task state; in the same run it removed a real finished worktree, skipped a dirty one and retired a task with no worktree. A task at `ready` that got a new product commit and `verify --task` was refused at `in-pr` (exit 2, status and history unchanged) with guidance to return to `in-progress`, and reached `in-pr` after going back through review and acceptance. A missing, other-engine or failed acceptance result was refused the same way; a commit touching only the task's own documents didn't block `in-pr`. `version check` reports 0.11.0 -> 0.11.1 (patch). Docs wording was checked in review; Python 3.10 is covered by the required CI matrix.

## Time and usage

- Track: small, 9 acceptance criteria
- Elapsed: 13 minutes
- Tokens: about 3,838,000 (approximate)
- Budget: 90 minutes, unlimited tokens
- Overruns: none

Pull request: https://github.com/iarekk/agent-harness/pull/15
