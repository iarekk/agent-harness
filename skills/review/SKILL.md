---
name: review
description: Prepare an independent review handoff, including the actual diff, project checks, and acceptance criteria.
---

From the task worktree collect the diff against the agreed base, including uncommitted changes if applicable. Name any untracked files that belong to the change; the simplest way to review everything is to commit task work on its branch first. Give the base and diff, plus the absolute paths of `BRIEF.md` (in the worktree's `.harness/tasks/<id>/`) and `evidence.json` (in the primary checkout's `.harness/state/<id>/`; `task show` prints both), to `harness:reviewer` in a fresh context. Keep findings actionable and record the disposition in `HANDOFF.md`; it's committed and public, so keep secrets, local paths, and private data out. Re-review after substantive fixes. When the review has no blocking findings, commit the work to the task branch and mark it `ready` without waiting to be asked.
