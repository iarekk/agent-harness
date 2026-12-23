# Handoff

## Changes and evidence

Engine (`engine/harness.py`, 0.5.0):
- New `STATE = ".harness/state"`. `task_dir` now points at `<primary>/.harness/state/<id>/` (task.json, evidence.json); new `documents_dir` = `<worktree>/.harness/tasks/<id>/` (BRIEF.md, HANDOFF.md). `all_tasks`, `worktree clean`, `retire` use state. `worktree clean` now reads the primary checkout's state folder (it used the current checkout's folder before).
- `task new`: refuses if `.harness/tasks/<id>/` exists in the current worktree ("task ids are permanent, choose another") or if `state/<id>` already exists. Both checks run before anything is written. Writes state to primary, documents to the worktree, and prints the documents folder.
- `task show`: adds computed `documents` (the path in the worktree that has the task branch checked out, from `git worktree list`; otherwise `.harness/tasks/<id> on <branch>`) and `state`. These are not stored in task.json.
- `fingerprint`: skips only `.harness/tasks/<id>/<name>.md` (direct children) and `.harness/state/`. Other tasks' documents and non-.md files under `.harness/tasks/` are hashed.
- `init`/`upgrade` write `.harness/.gitignore` = `state/`. `upgrade` finds 0.4.0 records (untracked `task.json` under primary `.harness/tasks/*/`). It refuses and lists them if any is in-progress/in-review/ready/in-pr, and refuses if a `state/<id>` already exists. Both checks run before anything is written. Otherwise it moves each whole folder (Markdown included) into `state/` and removes `.harness/tasks/` if it is left empty.
- `doctor [records]`: checks that `.harness/.gitignore` contains `state/` (advisory while the engine is outdated, as before). New line `[records] tracked task state` fails if any `task.json`/`evidence.json` is tracked under `.harness/`. Like the old records check, both run only in adopting projects, not in the source repo. `[legacy]` is unchanged.
- GUIDANCE block: documents committed and public, state local; brief commit at start is pre-authorized.

Other files: `plugin.json` 0.5.0; root `.gitignore` `.harness/tasks/` -> `.harness/state/`; new ADR 0005; status notes on 0002 and 0004; ARCHITECTURE, CONCEPTS, ADOPTING, README; skills start (new step 5 commits the brief and handoff stub), task, review, pr (summary kept, may link the brief by repo-relative path, ADR no longer has to be written before cleanup), harness, verify.

Tests (`tests/test_engine.py`): existing tests updated for the new paths. `setup_task` and the cleanup test now commit the brief through a `new_task` helper, because `git worktree remove` and the `ready` clean-tree gate reject untracked documents. New tests:
- `test_documents_live_on_the_task_branch_and_state_in_the_primary_checkout` (AC1, AC2, show paths, duplicate state)
- `test_fingerprint_skips_only_this_tasks_markdown` (AC3)
- `test_merged_documents_stay_and_their_id_cannot_be_reused` (AC4)
- `test_upgrade_moves_finished_records_into_state` and `test_upgrade_refuses_while_a_task_is_active` (AC5)
- `test_doctor_fails_on_tracked_task_state` (AC6)

Observed:
- `python3 -m unittest discover -s tests`: 18 tests OK (Python 3.15.3).
- `python3 <primary checkout>/engine/harness.py verify --task task-documents` (primary engine 0.4.0): `[test] PASS`, exit 0. The evidence was written to the old-layout record folder.
- Python 3.10 was NOT run, because no 3.10 interpreter is installed locally. Only `ast.parse(..., feature_version=(3, 10))` was checked, for both files. CI covers 3.10.

## Remaining risks

- This repo's own migration after merge: the root `.gitignore` no longer ignores `.harness/tasks/`, so the primary checkout's existing 0.4.0 records (this task included) become untracked files. `upgrade` refuses in the source repo. Someone has to move `<primary>/.harness/tasks/*` to `.harness/state/` by hand once nothing is active. Until then the 0.5.0 engine won't see those tasks, and `worktree new` without `--base` will refuse because the primary tree is dirty. This task's lifecycle should stay on the primary's 0.4.0 engine until it merges.
- `init` run with 0.5.0 on an existing 0.4.0 adoption rewrites `.harness/.gitignore` to `state/` without moving records, which exposes them as untracked. `upgrade` is the supported path; `init` doesn't detect this case.
- The `harness:setup` skill wasn't changed (not in the brief's skill list). It doesn't mention that `upgrade` may refuse while tasks are active; the error message lists them.
- `pr` skill step 6 now says to commit and push the handoff's PR-URL update with the next update. That is a record-only commit, which the brief allows, but the wording is mine.

## Review and disposition

## Review disposition

- Independent review: one blocking finding, fixed. The `pr` skill could leave `HANDOFF.md` or `BRIEF.md` edited but uncommitted after the PR opened or after feedback, which would make cleanup refuse the worktree. It now commits the PR-link update right away, records decision changes before the feedback commit, and commits any pending document edits before merging.
- Non-blocking, fixed: cleanup wording no longer claims documents always survive (an abandoned, never-pushed branch is deleted); the implementer role notes the handoff is public; `AGENTS.md` cites ADRs 0004 and 0005; `ADOPTING.md` explains moving a planned task's brief by hand; the setup skill notes that `upgrade` refuses while tasks are active.
- Accepted as is: the fingerprint skips the whole ignored `state/` folder; `upgrade` moves only folders containing `task.json`; `task show` refuses a symlinked documents folder rather than printing a fallback.
- Rollout in this repository: clean up this task with the 0.4.0 engine before pulling 0.5.0, so no old-layout record is left behind.
- Pull request: https://github.com/iarekk/agent-harness/pull/8
