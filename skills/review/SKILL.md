---
name: review
description: Prepare an independent review handoff, including the actual diff, project checks, and acceptance criteria.
---

The reviewer can't run Git, so hand it the change as a patch.
From the task worktree run `python3 .harness/harness.py review patch`, with `--include <path>` for each untracked file or directory that belongs to the change (add `--base <ref>` only when the agreed base isn't the task's).
It writes one patch of the committed, staged and unstaged changes plus the included files against the merge-base with the base, to `.harness/state/<id>/review.patch` in the primary checkout, and prints its absolute path, the base, one line per file, its size, and `Untracked, not included:`.
Resolve every file on that list: rerun with `--include` for it, or tell the reviewer why it isn't part of the change.
If a changed binary file matters to the review, say so; `--binary` carries its content.
Pass the patch path, and say the patch is the change under review.
When the patch is at most 50 KB, also pass it inline; when it's larger, pass the per-file status lines and the size from the command's output with the path, so the reviewer knows what to read.
If `python3 .harness/harness.py review patch --help` fails (an older vendored engine), or `review patch` itself fails (for example on Git older than 2.28, which it needs), instead collect the diff against the agreed base, including uncommitted changes if applicable, and name any untracked files that belong to the change; the simplest way to review everything is to commit task work on its branch first.
Always give the base and the patch (or diff), plus the absolute paths of `BRIEF.md` (in the worktree's `.harness/tasks/<id>/`) and `evidence.json` (in the primary checkout's `.harness/state/<id>/`; `task show` prints both), to `harness:reviewer` in a fresh context.
Keep findings actionable and record the disposition in `HANDOFF.md`; it's committed and public, so keep secrets, local paths, and private data out.
Re-review after substantive fixes.
When the review has no blocking findings, commit the work to the task branch and continue with user acceptance (the `harness:uat` skill), then `ready`, without waiting to be asked.
When reviewing a pull request description or a handoff, a skipped acceptance needs a stated reason.
