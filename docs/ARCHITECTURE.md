# Architecture map

| Entry point | Responsibility |
| --- | --- |
| `.github/plugin/marketplace.json` | A one-plugin catalog for persistent CLI installs. It points at this repository's root. |
| `plugin.json`, `agents/`, `skills/` | Copilot CLI roles and procedures. No hooks, external services, or automatic remote actions. |
| `engine/harness.py` | Stdlib-only CLI. It adopts a project, runs its checks, manages record state, writes review patches, and wraps Git worktrees. It has no Copilot dependency. |
| `harness.json` | This repo's own verification config and version gate (the engine's `VERSION` and `plugin.json` must agree and bump together). Other projects define their own. |
| `tests/test_engine.py` | Integration tests against disposable Git repositories and worktrees. |
| `tests/test_docs.py` | Drift checks for `docs/WORKFLOW.md` and `docs/REFERENCE.md`: it imports the engine to compare their commands, state diagram and quoted engine messages with the parser, `NEXT_STATUS` and the engine source, and lists `skills/` and `agents/` to compare the skills and agents. |
| `docs/UAT.md` | This repo's user acceptance scenarios: adopting the harness in a throwaway project and driving a task with the engine CLI. |
| `.github/workflows/ci.yml` | Runs the unit tests on the latest Ubuntu with Python 3.10 and the newest stable 3.x for pull requests and pushes to `main`. On pull requests a `version` job runs `version check` against the PR's base with full history. The `tests` job is the single required check and fails unless every Python leg succeeds and, on pull requests, the version check passes. |

## Task data and checks

Each task has two folders ([ADR 0005](adr/0005-commit-task-documents-keep-state-local.md)).
Its documents, `BRIEF.md` for the acceptance contract and `HANDOFF.md` for review notes, live at `.harness/tasks/<id>/` in the task worktree.
`task new` writes them there (the `HANDOFF.md` stub has the headings `## Changes and evidence`, `## Review and disposition`, `## User acceptance`, and `## Time and usage`), and they are committed on the task branch when the task starts, so they reach the pull request and stay in history.
They are public, so they hold no secrets, local paths, or private data.
Its machine state, `task.json` (status, track, branch, optional PR base), `evidence.json` (the engine's last task check result), `uat.json` (the recorded acceptance outcome), and any acceptance artifacts under `uat/`, lives in the primary checkout at `.harness/state/<id>/`, which `.harness/.gitignore` keeps out of Git; every worktree reads the same state.
`task show` prints both paths.
`task new` refuses an id whose documents already exist, so ids stay unique once merged.
The pull request description still summarizes the change, its decisions, their reasons, and its verification, and the squash commit takes that description as its message.
Removing the worktree of a merged or abandoned task also deletes its local branch and state unless `--keep-branch` or `--keep-record` is given; `worktree clean` does this for every finished task, but removes a path only when it is the task's own clean worktree on its recorded branch; any other checkout or directory there, or a dirty worktree, makes it skip the task and keep its branch and state.
Cleanup never deletes committed documents; an abandoned task's documents survive only if its branch was pushed or merged.
Decisions that constrain future work become ADRs.
The task branch follows `harness.json`'s `branch` pattern (default `iarekk/{id}`); its worktree is the primary checkout's sibling `<repo>.worktrees/<id>`.
The engine finds the current task by matching the checked-out branch against the task state.

The state sequence is `planned`, `in-progress`, `in-review`, `in-uat`, `ready`, `in-pr`, then `merged` ([ADR 0008](adr/0008-accept-the-change-as-a-user-before-ready.md)).
Work returns to `in-progress` from review, acceptance, ready, or an open PR, and any active task can be `abandoned`.
The engine requires passing evidence for the current snapshot before entry to `in-review`, `in-uat`, `ready`, or `in-pr`, and a clean working tree before `in-uat`, `ready`, or `in-pr`.
In `in-uat`, `task uat passed|failed|skipped` (failed and skipped need `--reason`) writes `uat.json` with the outcome, reason, engine version, and the evidence fingerprint, and refuses when the current fingerprint differs from it, so files changed or created during acceptance are caught.
Both `in-uat -> ready` and `ready -> in-pr` require a `passed` or `skipped` result whose fingerprint and engine match the current ones.
Because `task uat` runs only in `in-uat`, a task at `ready` whose result is missing or stale (for example after verifying changed project inputs) gets fresh acceptance by returning to `in-progress` and repeating verification, review, and acceptance; `task show` reports the acceptance outcome and whether it is current, not whether verification evidence is fresh.
The engine doesn't read `docs/UAT.md`; `init` writes a starter and `upgrade` adds it when missing, never overwriting it.
Before `ready` or `in-pr` it also applies the approval gate ([ADR 0006](adr/0006-record-approvals-for-high-risk-changes.md)): for each high-risk category in `approvals`, taken as the union of the merge-base's `harness.json` (absent or invalid there adds nothing) and the branch's, so a branch can't weaken its own gate, if a file changed between the merge-base with the task's base (its `base`, else `origin/HEAD`, else the default local branch; a recorded base that doesn't resolve falls back to the latter two) and `HEAD` matches one of its globs, the committed `BRIEF.md` must have a `- Approved: <category> ...` line under `## Risk and approvals`, which `task approve` writes (the first approval replaces a lone `None.` placeholder).
Task documents under `.harness/tasks/` never match.
When `harness.json` configures `version`, it then applies the version gate ([ADR 0007](adr/0007-require-a-version-bump-for-behavior-changes.md)), the same check `version check` runs in CI: if a path outside the `exempt` globs and `.harness/tasks/` changed since that merge-base (the settings come from `HEAD`'s committed `harness.json`; a file absent at the merge-base is left out, and with none there it passes with a note), the version read with each `files` regex at `HEAD` and at the merge-base (via `git show`) must agree across files and advance by exactly one step, and a major step needs a `major-version` approval line in a `.harness/tasks/*/BRIEF.md` changed on the branch.
It never talks to GitHub for transitions; the skills check PR state with `gh`.
`init` and `doctor` use `gh`, when available, only to report whether the default branch is protected.
It hashes tracked and non-ignored untracked project files (including executable bits and symlink targets; not the linked files themselves), excluding only the task's own `.harness/tasks/<id>/*.md` documents and the state folder.
Editing this task's own Markdown documents doesn't stale the evidence; other files under `.harness/tasks/` do.
It compares inputs before and after the checks to catch changes made during verification.
A Git commit of unchanged files does not invalidate evidence; a source edit or a changed check configuration does.

**Verification ownership** ([ADR 0010](adr/0010-verify-at-the-coordinator-review-boundary.md)).
The implementer runs focused checks and reports exact commands, outcomes, and skips without producing task evidence by default.
The coordinator or manual task driver owns the full configured `verify --task` run at the review boundary, including after PR fixes; a standalone implementer runs it only on explicit request.
On resume the driver uses the intended `task status` transition to test for current passing evidence and runs the configured checks only when that gate requires them.
Before preparing a new task-review patch, the coordinator passes the review gate and reads the evidence's engine version and fingerprint.
The handoff binds the disposition to that pair, including the justified exception for a small PR fix.
Before acceptance, the workflow requires a matching disposition and requires the engine gate to establish that the passing evidence is current.
Fresh verification on a changed snapshot does not renew the review; if the binding or freshness is unproven, the workflow goes back through review.
For every merge path, the PR skill requires a clean recorded branch at GitHub's current head SHA and current acceptance whose engine and fingerprint match both the review disposition and passing task evidence.
After waiting for CI or running the no-CI fresh check, the skill revalidates and requests a protected merge matched to that same SHA.
This changes the workflow, not the engine's checks, records, or gates.
Bounded acceptance reruns ([ADR 0011](adr/0011-scope-acceptance-reruns-with-provenance.md)) combine executed and demonstrated unaffected passes in a handoff ledger with source provenance and ignored artifacts, then record a new aggregate through `task uat`.
Unknown dependency impact expands coverage; isolation and owner-authored maturity policy control concurrency and lighter acceptance without changing engine contracts.
Baseline `verify`, CI, and the required fresh PR-head run for merges without CI are unchanged.
Residual device acceptance ([ADR 0012](adr/0012-keep-device-acceptance-residual-and-observable.md)) adds criterion proof maps, explicit Device gates, scenario-specific advisory action/dump limits, and accounting in the existing summary ledger.
These are prompt/template guardrails, not new engine parsing or gates; verified-snapshot artifacts and validated disposable runtimes avoid duplicate execution without weakening ADR 0011 provenance.

Each `task.json` also records a `history` of `{"status", "at"}` entries (UTC ISO-8601, such as `2026-12-24T10:05:00+00:00`): `task new` writes `planned`, and every successful `task status` transition, including `merged` and `abandoned`, appends one; a refused transition appends nothing.
It also holds an advisory `budget` of `{"minutes", "tokens"}`, each a positive integer or `null` for unlimited, set by `task new --time-budget M --token-budget N` and changed by `task budget [id] [--time M] [--tokens N]` (`unlimited` clears a value; an omitted flag keeps it).
`task.json` is the source of truth; the task's `BRIEF.md` carries a public mirror as the first line of `## Goal and scope`, such as `- Budget: 90 minutes, unlimited tokens` or `- Budget: unlimited`.
`task new` writes it only when given a budget flag, and `task budget`, which runs only on the task branch like `task approve`, replaces the section's existing `- Budget: ` line or inserts one after the heading, leaving the rest of the brief byte for byte, and refuses when the heading is missing.
The engine never parses that line.
`task show` reports `budget` (`null` values for records without one), `elapsed_seconds`, the seconds spent in `in-progress`, `in-review`, and `in-uat` summed from `history` (an open interval counts up to now, negative intervals count as 0), and, only when `budget.minutes` is set, `over_time` (`elapsed_seconds > minutes * 60`, or `null` when `elapsed_seconds` is `null`, so an unknown elapsed time isn't reported as within budget).
Budgets never block a transition or a check, and the engine doesn't track tokens used.
Records written before 0.10.0 have neither key: they stay valid, report `elapsed_seconds: null`, and start `history` at their next transition.
A malformed `history` or `budget` makes the record invalid.
Budget edits don't stale evidence, because the fingerprint skips the task's own documents, but like an approval they must be committed before `in-uat`, `ready`, or `in-pr`.

**Budgets and watchdog** ([ADR 0009](adr/0009-budgets-and-watchdog.md)).
The watchdog lives in the coordinator's `harness` skill, not the engine, because subagent status, tool-call counts, session token usage, and scheduled prompts exist only inside the Copilot session.
It is advisory: it never stops an agent or a check without the user's explicit agreement.
`harness:start` offers a time budget (`1h`, `2h`, `3h`, a number of minutes, `unlimited`, or an estimate from past handoffs) and always passes both `task new` budget flags.
The coordinator runs the implementer in the background and re-arms a scheduled prompt every 600 s, every 120 s while `task show` reports `progress`, and never later than the next 80% or 100% threshold of a time budget.
At 80% of each budget value it warns once; at 100% it asks the running agent to wrap up and offers to extend (`task budget` and a commit of the brief only), let it finish, or stop it.
It reports a suspected stall when a subagent's tool-call count is unchanged across two wakes, when `progress.stale` is true, or when a check has been quiet for 5 × `heartbeat_seconds` while the 1-minute load, read with the engine's Python, is at least the CPU count, and asks the user what to do.
Tokens are summed from the session store since the task first went `in-progress` and are always reported as approximate, or as unknown.
The schedule ends once the task leaves `in-progress`, `in-review`, and `in-uat`, or is abandoned.
Without background subagents or scheduled prompts, the implementer runs in the foreground with the same checks at step boundaries.
Before `ready`, the coordinator fills in the handoff's `## Time and usage` in a fixed format (track and criteria count, elapsed minutes, approximate tokens, budget, overruns); `harness:start` parses those sections in the worktree to estimate later budgets.
The engine reads none of this, and the section is outside the fingerprint like the rest of the task's documents.

The fingerprint isn't a sandbox, an attestation, or a substitute for CI.
It doesn't capture ignored files, service state, or dependencies outside the working tree, and a recorded acceptance result says only that someone reported that outcome on that snapshot.
Submodules aren't covered by task evidence.
A reviewer still needs the actual diff and the agreed brief; a human still decides when to publish and merge.

**Review patch.**
`harness:reviewer` has only read and search tools, so `review patch [--task <id>] [--base <ref>] [--include <path>]... [--binary]` hands it the change as one file.
It runs only in the task's worktree on its recorded branch (`--task` defaults to the current task branch and is refused elsewhere, as `task status` is) and measures from the same merge-base as the approval and version gates (`change_base`; an explicit `--base` wins, one that doesn't resolve exits 2, and so does having no base at all).
It copies the worktree's index (keeping its mtime, so Git's racy-clean check still works; without one it starts from `read-tree HEAD`) into a temporary directory outside the repository and, under `GIT_INDEX_FILE`, stages tracked changes (`add -u`) and the `--include` paths, writing new objects to a temporary object directory that borrows the real one as an alternate; then it diffs the merge-base against that index.
So the patch holds committed, staged and unstaged changes, deletions, mode changes, staged new files, and the selected untracked files, as they are in the working tree, while the real index, working tree, refs and stash stay untouched and no object is added to the repository.
It isn't perfectly inert: Git may refresh the mtimes of existing objects it reads, and clean filters such as Git LFS may write to their own stores.
Untracked files are opt-in: every non-ignored untracked file not selected is listed under `Untracked, not included:` (or `none`), and an `--include` that is missing, ignored, outside the repository, or inside `.git` exits 2.
`--include` paths are relative to the current directory and taken literally.
Ignored files and submodule contents never go in.
The diff is forced portable whatever the user's Git config: `--no-ext-diff --no-textconv --no-color --no-renames --no-relative --submodule=short` with `a/` and `b/` prefixes, plus `--unified=3` for the patch itself (so `diff.context` can't drop the context `git apply` needs), and `core.fsmonitor`, `core.splitIndex` and `core.untrackedCache` off for its Git calls; with `--no-renames` a rename shows as a deletion and an addition.
So `git apply --index` at the merge-base reproduces the working tree.
It needs Git 2.28 or newer (for `--no-relative`); older Git makes it exit 2, and the skills then fall back to passing the diff.
Binary files show as `Binary files ... differ` and are marked `(binary)` in the summary unless `--binary` (with `--full-index`) carries their content.
The patch replaces `.harness/state/<id>/review.patch` in the primary checkout only on success; the command prints its path, `Base: <name> (<short merge-base>)`, one status line per file, its size in bytes and lines, and `No changes against <name>` for an empty patch.
The file is in local state, so it's ignored and outside the fingerprint: it never blocks a transition and never affects evidence, and no gate reads it.
The `review` skill supplies it for task review, including through the `harness` and `pr` skills, and falls back to the diff when the project's engine predates the command or the command fails.
PR description accuracy checks use the committed diff or reuse the applicable review patch; they do not create a new task review.

`verify` runs each check without a shell in its own process group (where the platform has them) and forwards its stdout and stderr through reader threads as bytes arrive, so partial lines such as test dots appear at once, noting when it last printed.
Checks therefore don't see a terminal and some drop colours.
Checks run with `PYTHONUNBUFFERED=1` unless the environment already sets it, because piped Python output is otherwise block-buffered, which overstates quiet time and loses output on timeout.
If `verify`'s own output closes, the readers keep draining the check's pipes and drop the output, so the check never blocks.
Every `heartbeat_seconds` (default 30) while a check runs, `verify` prints `[<check>] still running: <elapsed>s elapsed, quiet <quiet>s, load <1-minute load> on <n> CPUs` to stderr; the load part is left out where `os.getloadavg` is unavailable.
With `--task`, it also records `progress` in `evidence.json`: the check's name, the interval, and `started`, `last_output` (null until it prints), and `last_progress` as UTC ISO-8601 times, and removes it when the run ends, including on errors, Ctrl-C, SIGTERM, and SIGHUP.
Progress never makes evidence fresh or passing.
`task show` reports it under `progress`, with `stale: true` once `last_progress` is more than three intervals old, as when `verify` was killed.
The engine never stops a check for being quiet; the coordinator judges from quiet time and load.
On `timeout_seconds`, `verify` sends the whole group SIGTERM, then SIGKILL after two seconds, reports elapsed time, quiet time, and load, and records exit code 124.
Before each full task run, the owner records its pending launch in ignored `verification-retry.md` and retains stdout and stderr in an observable per-run log under task state, together with the actual exit status in the note once known.
An interrupted or unknown initial run counts as a possible timeout because an earlier check can time out before the engine writes its final results.
The owner may retry once per unchanged snapshot and marks that allowance spent in the launch note before running, without dirtying a PR head.
A spent retry without a confirmed pass, including an interrupted retry or a non-timeout failure, blocks another run unless verified inputs change or the user explicitly directs it.
The coordinator reports timeout diagnostics without private data; the engine and watchdog don't manage retries or read the note or logs.
Interrupting `verify` with Ctrl-C, SIGTERM, or SIGHUP stops the running check's group the same way (SIGTERM and SIGHUP exit with 128 plus the signal number); only SIGKILL leaves the check running, and then its progress goes stale.
