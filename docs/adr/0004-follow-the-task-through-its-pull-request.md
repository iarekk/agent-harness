# 0004: Follow the task through its pull request

**Status:** Amended by [0005](0005-commit-task-documents-keep-state-local.md): `BRIEF.md` and `HANDOFF.md` are committed on the task branch; task status and evidence move to `.harness/state/<id>/` and stay local.
Record-only commits on the task branch are pre-authorized.
Amended by [0008](0008-accept-the-change-as-a-user-before-ready.md): an `in-uat` acceptance stage sits between `in-review` and `ready`.

**Decision:** A task ends when its pull request is merged, not when the code is written.
The lifecycle is `planned`, `in-progress`, `in-review`, `ready`, `in-pr`, `merged`, with `abandoned` for dropped work.
PR feedback sends a task back to `in-progress`.
Small fixes need passing checks; behavior, API, or scope changes need another independent review.

Task records live in the primary checkout under `.harness/tasks/<id>/` and are not committed.
A record committed on the task branch would reach the default branch through the merge and keep showing `in-pr` forever, because `merged` can only be recorded after the merge.
The pull request carries what reviewers need; the forge holds the durable history.

Task branches follow a configurable pattern, the literal `iarekk/{id}` by default, and the record stores the branch name.
The engine maps branches to tasks through the record, not a fixed prefix.
That keeps branch names free of tooling details and matches common team conventions.

Git authority is a default policy, so users don't restate it per prompt:
- Agents commit only to the task branch.
- They push and open or update a pull request when the user asks for one or for feedback to be addressed.
- They squash-merge only on request, after required checks and approvals pass, without bypassing protection.
- They never force-push or rewrite shared branches.

Server-side protection backs this up.
`init` and `doctor` report whether the GitHub default branch is protected.

The engine stays host-neutral: it gates transitions on local evidence and a clean tree.
The `harness:pr` skill uses `gh` for pull requests, feedback threads, and merging.
