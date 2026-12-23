# Brief

## Goal and scope

High-risk changes need a human's agreement, recorded in the committed brief before the work, with an engine check as a backstop. Engine and plugin version 0.6.0.

High-risk categories: `auth` (authentication and authorization), `payments`, `data-deletion`, `secrets`, `migrations`, `production-config`, `major-version`.

In scope:
- A `## Risk and approvals` section in the brief template for both tracks, defaulting to "None".
- `task approve <category> --by "<name>" [--note "<text>"]`, run from the task worktree (current task by branch, or `--task <id>`). It appends a fixed-format line under that section of the task's committed `BRIEF.md`: `- Approved: <category> by <name> on <YYYY-MM-DD>: <note>` (`: <note>` only when given). It creates the section if missing. Unknown categories are rejected.
- Optional `harness.json` `"approvals"`: an object mapping a category to a list of path globs (`fnmatchcase`; `*` also matches `/`, documented). Invalid config (unknown category, non-list, non-string globs) fails `verify` and `doctor` as a `harness.json` error.
- Engine gate at `ready` and `in-pr`: for each configured category whose globs match a file changed between the merge-base with the task's base (the task's `base`, else `origin/HEAD`'s branch, else the default local branch) and `HEAD`, the task's committed `BRIEF.md` must contain an approval line for that category; otherwise the transition fails naming the category and the matching paths. Task documents under `.harness/tasks/` are never matched.
- Roles:
  - The planner flags the categories a task touches in the brief.
  - The `harness:start` skill gets the user's explicit agreement for each flagged category and runs `task approve` before `in-progress`, quoting the user's words in the note.
  - The implementer stops and reports if the work turns out to touch an unflagged category.
  - The reviewer treats an unapproved high-risk change as a blocking finding.
  - Only the coordinator runs `task approve`, and only on the user's explicit words.
- ADR 0006. `ADOPTING.md` explains the config, recommends CODEOWNERS or required reviewers on risky paths as the server-side control, and says the engine record is the session's statement, not proof of who approved. `ARCHITECTURE.md` and the managed `AGENTS.md` block mention the gate.

Out of scope: authenticating approvers; GitHub-side enforcement; the version-bump gate (it will reuse `major-version` approvals); UAT.

Lifecycle commands for this task run with the primary checkout's engine, since the worktree's `.harness/harness.py` points at the changing engine.

## Acceptance criteria

1. With `"approvals": {"migrations": ["db/*"]}`, a committed change to `db/001.sql` makes `task status ready` fail with a message naming `migrations` and `db/001.sql`.
2. After `task approve migrations --by "Jane"` and committing the brief, `ready` succeeds, and the brief contains `- Approved: migrations by Jane on <today>`.
3. Changes that match no configured glob need no approval; with no `approvals` config there is no gate.
4. `task approve unknown-thing --by X` exits 2 naming the allowed categories.
5. `"approvals": {"migrations": "db/*"}` or an unknown category key fails `verify` and `doctor` with a `harness.json` error.
6. A new task's `BRIEF.md` has a `## Risk and approvals` section reading "None".
7. Tests updated and passing; engine `VERSION` and `plugin.json` are 0.6.0.

## Risk and approvals

None.

## Design and rollout

- **Approvals are fixed-format lines in the committed brief, written by `task approve`.** Why: visible to pull request reviewers and kept in history, with one place to look; the engine reads a format it wrote itself. Rejected: local `task.json` (invisible in the PR and deleted after merge) and free-form brief text (not machine-checkable).
- **Enforcement is layered: roles and skills always, an engine path gate when globs are configured, and server-side review recommended.** Why: the engine record is the agent's attestation, not proof of who approved, so real assurance comes from human review on protected paths. Categories without configured paths stay with planner and reviewer judgment. Rejected: skills only (no backstop).
- **The gate combines the base revision's and the branch's `approvals` rules** (added during implementation, approved by the coordinator). Why: a branch can't weaken its own gate by editing `harness.json`. Rejected: reading only the branch's config.
- **`task approve` replaces a lone `None.` placeholder** with the first approval line.
- **The engine gate runs at `ready` and `in-pr`**, the earliest point where the changed paths are final and committed. "Approve before acting" is enforced by the `harness:start` skill.
- **Version 0.6.0** for engine and plugin.
