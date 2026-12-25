# 0006: Record approvals for high-risk changes

**Status:** Accepted.
Builds on [0005](0005-commit-task-documents-keep-state-local.md).

**Decision:** Changes in a high-risk category need the user's explicit agreement before the work, recorded in the task's committed `BRIEF.md`.
The categories are `auth` (authentication and authorization), `payments`, `data-deletion`, `secrets`, `migrations`, `production-config`, and `major-version`.

Every brief has a `## Risk and approvals` section, `None.` by default.
The planner flags the categories a task touches.
The `harness:start` skill asks the user to agree to each flagged category and, only on their explicit words, runs `task approve <category> --by "<name>" [--note "<text>"]`, which appends `- Approved: <category> by <name> on <YYYY-MM-DD>: <note>` to that section (the first approval replaces a lone `None.` placeholder), then commits the brief before `in-progress`.
Only the coordinator runs `task approve`.
The implementer stops and reports a high-risk category the brief doesn't approve, and the reviewer treats an unapproved high-risk change as blocking.

Approvals are fixed-format lines in the committed brief.
They're visible to pull request reviewers and stay in history, and the engine checks a format it wrote itself.
Local `task.json` was rejected because it's invisible in the pull request and deleted after merge; free-form brief text was rejected because it can't be checked.

Enforcement is layered.
Roles and skills always apply.
When `harness.json` maps categories to path globs under `approvals`, the engine refuses `ready` and `in-pr` if a file changed since the merge-base with the task's base matches a category the committed brief doesn't approve; task documents never match.
The rules are the union of the merge-base's `harness.json` and the branch's, so a branch can't weaken its own gate; reading only the branch's config was rejected for that reason.
A config that is absent or invalid at the merge-base adds no rules, so adopting or repairing `approvals` isn't blocked by history.
A recorded base that doesn't resolve falls back to `origin/HEAD` and the default local branch; with no resolvable base the branch's own rules still fail closed, while a branch without rules has no gate.
Those are the earliest transitions where the changed paths are final and committed; approving before acting is the start skill's job.
Categories without globs stay with the planner's and reviewer's judgment.
Skills alone were rejected because they have no backstop.

The engine record is the session's attestation, not proof of who approved: the name is whatever the agent was told, and the brief is editable on the branch.
Real assurance comes from server-side review of protected paths, such as CODEOWNERS or required reviewers, which `ADOPTING.md` recommends.
Authenticating approvers and GitHub-side enforcement are out of scope.
The version-bump gate ([0007](0007-require-a-version-bump-for-behavior-changes.md)) reuses `major-version` approvals.
