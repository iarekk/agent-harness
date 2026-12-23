# Architecture map

| Entry point | Responsibility |
| --- | --- |
| `plugin.json`, `agents/`, `skills/` | Copilot CLI roles and procedures. No hooks, external services, or automatic remote actions. |
| `engine/harness.py` | Stdlib-only CLI. It adopts a project, runs its checks, manages record state, and wraps Git worktrees. It has no Copilot dependency. |
| `harness.json` | This repo's own verification config. Other projects define their own. |
| `tests/test_engine.py` | Integration tests against disposable Git repositories and worktrees. |

## Task data and checks

Each `tasks/<id>/` holds `task.json` for status and track, `BRIEF.md` for the acceptance contract, `HANDOFF.md` for review notes, and `evidence.json` for the engine's last task check result. The task branch is `harness/<id>` under the primary checkout's sibling `<repo>.worktrees/`. Tasks may be created from a selected Git commit. All records travel with the task branch.

The state sequence is `planned`, `in-progress`, `in-review`, then `done`; work can return from review or done to `in-progress`. The engine requires passing evidence for the current snapshot before entry to `in-review` or `done`. It hashes tracked and non-ignored untracked project files (including executable bits and symlink targets; not the linked files themselves), excluding the active task directory. It compares inputs before and after the checks to catch changes made during verification. A Git commit of unchanged files does not invalidate evidence; a source edit or a changed check configuration does.

The fingerprint isn't a sandbox, an attestation, or a substitute for CI. It doesn't capture ignored files, service state, dependencies outside the working tree, or manual acceptance. Submodules aren't covered by task evidence. A reviewer still needs the actual diff and the agreed brief; a human still owns publishing and merge decisions.
