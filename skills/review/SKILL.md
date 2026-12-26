---
name: review
description: Prepare an independent review handoff, including the actual diff, project checks, and acceptance criteria.
---

In every user-facing reply and handoff, lead with the result, finding, decision, or next action.
Omit greetings, canned thanks or apologies, generic praise, filler narration, and hedges that add no information.
Critique the work, not the person.
Distinguish verified from unverified, failed from not run, and known from approximate or unknown, and state what missing evidence prevents you from concluding.
Keep required questions, confirmations, formats, and content.

Before making a new task-review patch, get current passing evidence through `task status in-review` per `harness:verify`.
If already `in-review` and you cannot rely on a gate just passed on unchanged inputs (for example on resume), return to `in-progress` and apply the gate again; only run full checks if the gate requires them.
On a pass, read the `engine` and `fingerprint` from that task's passing `evidence.json` at the `state` path from `task show`.
Capture the pair before making the patch or fallback diff, and keep the inputs unchanged through capture; if you cannot establish that the patch and gated snapshot match, go back through the gate and make a new patch.

The reviewer can't run Git, so hand it the change as a patch.
From the task worktree run `python3 .harness/harness.py review patch`, with `--include <path>` for each untracked file or directory that belongs to the change (add `--base <ref>` only when the agreed base isn't the task's).
It writes one patch of the committed, staged and unstaged changes plus the included files against the merge-base with the base, to `.harness/state/<id>/review.patch` in the primary checkout, and prints its absolute path, the base, one line per file, its size, and `Untracked, not included:`.
Resolve every file on that list: rerun with `--include` for it, or tell the reviewer why it isn't part of the change.
If a changed binary file matters to the review, say so; `--binary` carries its content.
Pass the patch path, and say the patch is the change under review.
When the patch is at most 50 KB, also pass it inline; when it's larger, pass the per-file status lines and the size from the command's output with the path, so the reviewer knows what to read.
If `python3 .harness/harness.py review patch --help` fails (an older vendored engine), or `review patch` itself fails (for example on Git older than 2.28, which it needs), instead collect the diff against the agreed base, including uncommitted changes if applicable, and name any untracked files that belong to the change.
Always give the base, the patch (or diff), its captured engine and fingerprint, and the absolute brief and evidence paths to `harness:reviewer` in a fresh context.
The report is about that patch, not a later verification record.
Ask for a verified or unverified result per criterion and for weak or missing success- and error-path tests for each changed behavior where applicable.

## Bind the disposition

Record the disposition under `## Review and disposition` in `HANDOFF.md`, with `engine: <engine>` and `fingerprint: <fingerprint>` from the evidence captured for the review.
Record whether any blockers remain; never attach a later fingerprint to that disposition even if the later checks passed.
For independent review, include the criterion results and any evidence or coverage gaps without changing what blocks.
For a small, local PR fix exempt from independent review, capture the pair after the same gate and record the reason for the exception on that verified diff.
Supersede the previous disposition rather than leaving multiple active ones.
Keep findings actionable and omit secrets, local paths, and private data from the public handoff.
Re-review after substantive fixes.
When the review has no blocking findings, commit the work to the task branch and continue with user acceptance (the `harness:uat` skill), then `ready`, without waiting to be asked.
When reviewing a pull request description or a handoff, a skipped acceptance needs a stated reason.
