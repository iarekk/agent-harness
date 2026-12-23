# Architecture map

| Entry point | Responsibility |
| --- | --- |
| `.github/plugin/marketplace.json` | A one-plugin catalog for persistent CLI installs. It points at this repository's root. |
| `plugin.json`, `agents/`, `skills/` | Copilot CLI roles and procedures. No hooks, external services, or automatic remote actions. |
| `engine/harness.py` | Stdlib-only CLI. It adopts a project, runs its checks, manages record state, and wraps Git worktrees. It has no Copilot dependency. |
| `harness.json` | This repo's own verification config. Other projects define their own. |
| `tests/test_engine.py` | Integration tests against disposable Git repositories and worktrees. |
| `.github/workflows/ci.yml` | Runs the unit tests on the latest Ubuntu with Python 3.10 and the newest stable 3.x for pull requests and pushes to `main`. The `tests` job is the single required check and fails unless every Python leg succeeds. |

## Task data and checks

Each task record lives in the primary checkout at `.harness/tasks/<id>/`, which `.harness/.gitignore` keeps out of Git. It holds `task.json` (status, track, branch, optional PR base), `BRIEF.md` for the acceptance contract, `HANDOFF.md` for review notes, and `evidence.json` for the engine's last task check result. Every worktree of the repository reads the same records. Records are working state, not history. Before merge, the pull request description captures the change, its decisions, their reasons, and its verification, and the squash commit takes that description as its message. Removing the worktree of a merged or abandoned task also deletes its local branch and record unless `--keep-branch` or `--keep-record` is given; `worktree clean` does this for every finished task. Decisions that constrain future work become ADRs. The task branch follows `harness.json`'s `branch` pattern (default `iarekk/{id}`); its worktree is the primary checkout's sibling `<repo>.worktrees/<id>`. The engine finds the current task by matching the checked-out branch against the records.

The state sequence is `planned`, `in-progress`, `in-review`, `ready`, `in-pr`, then `merged`. Work returns to `in-progress` from review, ready, or an open PR, and any active task can be `abandoned`. The engine requires passing evidence for the current snapshot before entry to `in-review`, `ready`, or `in-pr`, and a clean working tree before `ready` or `in-pr`. It never talks to GitHub for transitions; the skills check PR state with `gh`. `init` and `doctor` use `gh`, when available, only to report whether the default branch is protected. It hashes tracked and non-ignored untracked project files (including executable bits and symlink targets; not the linked files themselves), excluding task records. It compares inputs before and after the checks to catch changes made during verification. A Git commit of unchanged files does not invalidate evidence; a source edit or a changed check configuration does.

The fingerprint isn't a sandbox, an attestation, or a substitute for CI. It doesn't capture ignored files, service state, dependencies outside the working tree, or manual acceptance. Submodules aren't covered by task evidence. A reviewer still needs the actual diff and the agreed brief; a human still decides when to publish and merge.
