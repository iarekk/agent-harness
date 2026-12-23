---
name: harness-review
description: Prepare an independent review handoff, including the actual diff, project checks, and acceptance criteria.
---

From the task worktree collect the diff against the agreed base, including uncommitted changes if applicable. Name any untracked files that belong to the change; the simplest way to review everything is to commit task work on its branch first when authorized. Give the base and diff, `BRIEF.md`, and `evidence.json` to `harness-reviewer` in a fresh context. Keep findings actionable and record the disposition in `HANDOFF.md`. Re-review after substantive fixes.
