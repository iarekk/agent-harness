# Brief

## Goal and scope

Commit each task's `BRIEF.md` and `HANDOFF.md` on its task branch under `.harness/tasks/<id>/`, so they land in the pull request and stay in Git history. Machine state (`task.json`, `evidence.json`) stays local, ignored, and shared across worktrees in the primary checkout under `.harness/state/<id>/`. Engine and plugin version 0.5.0.

In scope:
- Storage split: local state at `<primary>/.harness/state/<id>/{task.json,evidence.json}` (ignored via `.harness/.gitignore` = `state/`); committed documents at `<worktree>/.harness/tasks/<id>/{BRIEF.md,HANDOFF.md}`.
- `task new` writes state to the primary checkout and documents into the current worktree, prints the documents folder, and refuses if `.harness/tasks/<id>/` already exists (ids are permanent once merged).
- `task show` also reports the computed `documents` and `state` paths.
- The evidence fingerprint skips only `.harness/tasks/<id>/*.md` and the ignored state folder; other files under `.harness/tasks/` are hashed.
- `worktree remove`/`clean` delete only `state/<id>` (`--keep-record` keeps it); committed documents are never touched.
- `upgrade`: moves 0.4.0 local `.harness/tasks/*` folders (Markdown included) into `state/` and writes `state/` into `.harness/.gitignore`; refuses and lists active tasks if any are in `in-progress`, `in-review`, `ready`, or `in-pr`.
- `doctor`: `[records]` checks that `state/` is ignored; fails if a `task.json` or `evidence.json` is tracked under `.harness/`; `[legacy]` unchanged.
- This repo: root `.gitignore` entry becomes `.harness/state/`.
- Text: new ADR 0005 (amends 0002 and 0004, with status notes on those), `ARCHITECTURE.md`, `CONCEPTS.md`, `ADOPTING.md`, README, the managed `GUIDANCE` block, and the `start`, `task`, `review`, `pr`, `harness`, `verify` skills (brief committed when the task starts; PR description keeps its summary and may link the committed brief; ADRs no longer have to be written before cleanup; briefs and handoffs are public, so no secrets, local paths, or private data).

Out of scope: committing evidence or status; moving old briefs into Git; pruning `.harness/tasks/` on `main`; approvals, version gates, UAT (later tasks).

Lifecycle commands for this task run with the primary checkout's engine (`python3 <primary checkout>/engine/harness.py`), since the worktree's `.harness/harness.py` points at the changing engine.

## Acceptance criteria

1. After `worktree new x` and `task new x` (from inside the worktree): `<tree>/.harness/tasks/x/BRIEF.md` and `HANDOFF.md` exist and are untracked in the worktree; `<primary>/.harness/state/x/task.json` exists; `git status --porcelain` in the primary checkout is empty; a second `worktree new y` from the primary checkout succeeds.
2. `task list`, `task show`, and `task status` without an id still find the task by branch from any worktree.
3. Editing and committing `HANDOFF.md` after `verify --task` doesn't make evidence stale; editing a project file does; a non-`.md` file under `.harness/tasks/x/` changes the fingerprint.
4. After the task branch is merged into `main` and `worktree clean` runs, `state/x` is gone and `main` still has `.harness/tasks/x/BRIEF.md`; `task new x` in a new worktree from `main` then fails with a clear message.
5. `upgrade` on a 0.4.0 layout with only finished records moves them into `state/` and writes `state/` into `.harness/.gitignore`; `git status` shows only the managed-file diff. With an active record, `upgrade` refuses and lists it.
6. `doctor` fails when `.harness/tasks/x/task.json` is tracked.
7. Tests updated and passing on 3.10 and 3.x; `VERSION` and `plugin.json` are 0.5.0.

## Design and rollout

- **Separate folders for local state and committed documents** (`.harness/state/<id>/` ignored, `.harness/tasks/<id>/` tracked). Why: one purpose per folder, and cleanup can never delete a committed file. Rejected: one folder ignoring only `task.json`/`evidence.json`, which mixes tracked and ignored files and forces file-by-file cleanup.
- **The brief is committed when the task starts**, as the first task-branch commit (brief and handoff stub). Why: later changes to the agreed contract show up in the diff. This widens the "commit once review is clean" rule to include record-only commits on the task branch.
- **PR description keeps its summary** (Why / What changes / Decisions / Verification) and may link the committed brief by repository-relative path. Why: the squash commit message is what most readers see. Rejected: shrinking it to a pointer, which loses decisions from `git log`.
- **Upgrade moves 0.4.0 records into `state/` and refuses while a task is active.** Why: matches the "upgrade with nothing in flight" rule. Rejected: migrating active tasks into their worktrees.
- **Committed task folders accumulate on `main`.** Pruning is a later gardening decision.
- **Version 0.5.0** for engine and plugin.
