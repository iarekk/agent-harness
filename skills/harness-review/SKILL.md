---
name: harness-review
description: Prepare an independent review handoff, including the actual diff, project checks, and acceptance criteria.
---

From the task worktree collect the diff against the agreed base, including uncommitted changes if applicable. Name any untracked files that belong to the change; the simplest way to review everything is to commit task work on its branch first. Give the base and diff, plus the absolute paths of `BRIEF.md` and `evidence.json` from the task record folder (`task new` prints it; it's `.harness/tasks/<id>/` in the primary checkout), to `harness-reviewer` in a fresh context. Keep findings actionable and record the disposition in `HANDOFF.md`. Re-review after substantive fixes. When the review has no blocking findings, commit the work to the task branch and mark it `ready` without waiting to be asked.
