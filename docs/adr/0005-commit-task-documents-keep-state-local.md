# 0005: Commit task documents, keep task state local

**Status:** Amends [0002](0002-use-durable-handoffs-and-independent-review.md) and [0004](0004-follow-the-task-through-its-pull-request.md).

**Decision:** Each task's `BRIEF.md` and `HANDOFF.md` are committed on its task branch under `.harness/tasks/<id>/`, so they reach the pull request and stay in Git history. Machine state, `task.json` (status, track, branch, base) and `evidence.json`, stays local in the primary checkout under `.harness/state/<id>/`, which `.harness/.gitignore` ignores and every worktree shares.

Separate folders give each one purpose. Cleanup deletes only `state/<id>/` and can never remove a committed file. A single folder that ignored only `task.json` and `evidence.json` would mix tracked and ignored files and force file-by-file cleanup. Status stays local for the reason in 0004: a committed status would reach the default branch reading `in-pr`, because `merged` can only be recorded after the merge.

The brief is committed when the task starts, together with the handoff stub, as the first commit on the task branch. Later changes to the agreed contract then show up in the diff. This widens the rule that agents commit once review is clean: record-only commits on the task branch are also pre-authorized. Briefs and handoffs are public once pushed, so they hold no secrets, local paths, or private data.

The pull request description keeps its summary (why, what changes, decisions, verification) and may link the committed brief by its repository-relative path. Most readers see the squash commit message, so a description that only pointed at the brief would lose the decisions from `git log`.

Task ids are permanent once their documents are merged: `task new` refuses an id whose `.harness/tasks/<id>/` already exists. Committed task folders accumulate on the default branch; pruning them is a later gardening decision. Task evidence ignores only this task's `.harness/tasks/<id>/*.md` and the state folder, so editing the handoff doesn't make evidence stale, while any other file under `.harness/tasks/` counts as a project input.

`upgrade` moves local 0.4.0 records from `.harness/tasks/` into `.harness/state/` and ignores `state/` instead. It refuses while any task is `in-progress`, `in-review`, `ready`, or `in-pr`, matching the rule to upgrade with nothing in flight; migrating active tasks into their worktrees was rejected. Old briefs are not moved into Git. `doctor` fails if task state is tracked anywhere under `.harness/`.
