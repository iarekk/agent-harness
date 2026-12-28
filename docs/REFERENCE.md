# Look it up

A lookup page for the engine's commands, the plugin's skills and agents, the phrases that steer a task, the terms the docs use, and what to do when the engine refuses.
For how these fit together, see [the workflow](WORKFLOW.md).

## Commands

Run the engine as `python3 .harness/harness.py <command>` from a project, or from the shared checkout's `engine/harness.py` before adoption.
Each command's `--help` lists its flags.
Inside a task worktree, task commands default to the task for the current branch.

| Command | Purpose |
| --- | --- |
| `init` | Adopt the harness in a Git repository: vendor the engine and write `harness.json`, the managed `AGENTS.md` block, and starter docs, never overwriting existing files. |
| `upgrade` | Refresh the vendored engine, `.harness/.gitignore` and the managed `AGENTS.md` block from a reviewed checkout, adding a missing `docs/UAT.md`. |
| `doctor` | Report, without writing, whether the setup, check tools, push access, identity, merge settings, CI and branch protection are ready. |
| `verify` | Run the project's checks; with `--task`, record the result as the task's evidence. |
| `version` | Print the engine version. |
| `version check` | Check that changes since the base carry exactly one version step, exiting 1 if not. |
| `task new` | Create a task's brief and handoff in the worktree and its local record, with an optional `--track`, `--base` and budgets. |
| `task list` | List task records and their statuses. |
| `task show` | Show a task's status, paths, budget, elapsed time, acceptance result and any running check. |
| `task status` | Move a task to another status, applying that transition's gates. |
| `task approve` | Record the user's approval of a high-risk category in the task's `BRIEF.md`. |
| `task budget` | Change a task's advisory time or token budget in its record and its `BRIEF.md`. |
| `task uat` | Record the acceptance outcome, `passed`, `failed` or `skipped`, for a task in `in-uat`. |
| `review patch` | Write the task's change against its base to one patch file for the reviewer. |
| `worktree new` | Create a task's branch and worktree next to the primary checkout. |
| `worktree list` | List Git worktrees. |
| `worktree remove` | Remove a clean task worktree, and for a finished task its local branch and state. |
| `worktree clean` | Remove the worktrees, local branches and local state of every `merged` or `abandoned` task. |
| `feedback new` | Create `feedback/pending/<id>.md` in the current checkout/worktree, refusing to overwrite a draft. |
| `feedback list` | List pending feedback drafts in the current checkout/worktree. |

## Skills

Skills run in the coordinator, the default agent of your Copilot session.
Say a trigger phrase, or type the skill as a slash command, such as `/harness`.

| Skill | What it does | Trigger phrases |
| --- | --- | --- |
| `harness:harness` | Runs a task end to end: planner, worktree, implementer, review, acceptance, and the pull request on request. | `/harness` |
| `harness:start` | Opens a task from an approved brief: worktree, budget, committed brief, approvals, `in-progress`. | `/harness:start <id> --track small` or `--track feature` |
| `harness:task` | Checks or changes the current task from plain words. | "where are we", "ready for review", "send it back", "accept it", "drop it", "clean up" |
| `harness:pr` | Opens, updates and merges the task's pull request, then cleans up. | "open a PR", "ship it", "merge when green", "address the PR feedback", "merge it" |
| `harness:uat` | Runs user acceptance after a clean review, records it, and moves the task to `ready`. | "run acceptance", "UAT", "try it as a user" |
| `harness:review` | Prepares an independent review: the evidence gate, the review patch, and the recorded disposition. | "ready for review", "review it", through `harness:task` |
| `harness:verify` | Runs the project's checks and refreshes task evidence, with the full-run log and timeout policy. | Used by the coordinator before evidence-gated transitions. |
| `harness:setup` | Sets up, checks or upgrades the harness in a project, changing only what is missing or outdated. | "set up the harness", "check the harness setup", "is the harness OK", "upgrade the harness" |
| `harness:parallel` | Splits independent tasks into separate worktrees and coordinates their handoffs. | Ask to run independent tasks in parallel. |
| `harness:adr` | Records a lasting architecture decision in `docs/adr/`. | Offered after a merge when a decision constrains future work. |
| `harness:feedback` | Drafts generic feedback locally and optionally submits it to GitHub after preview and explicit approval. | `/feedback`, offered after a merge, or when the same obstacle occurs twice. |
| `harness:gardening` | Reviews pending feedback and recent handoffs, and proposes one scoped improvement for a recurring failure or stale guidance. | Ask to improve the harness from recurring failures. |

## Agents

Select an agent with `/agent`, or pass it to a prompt run with `--agent`.
The coordinator normally starts them for you.

| Agent | Role | Tools |
| --- | --- | --- |
| `harness:planner` | Turns requested behavior into a bounded, testable brief, with the track, the criteria count and any high-risk categories. | Read and search only. |
| `harness:implementer` | Implements one approved task in its worktree and hands off focused check results. | Read, search, edit and run commands. |
| `harness:reviewer` | Independently checks the review patch against the brief's acceptance criteria. | Read and search only. |
| `harness:acceptance` | Tries the reviewed change as a user, following the project's `docs/UAT.md`. | Read, search and run commands, without changing files. |

## Steering phrases

Say these to the coordinator in plain words; the `harness:harness`, `harness:task`, `harness:uat`, `harness:pr` and `harness:setup` skills map them to commands and gates.

| You say | What happens |
| --- | --- |
| "plan only", "just the brief", "don't open it yet" | It stops after approval without creating anything and shows how to continue, with a proposed placeholder ID and a copyable command for a [single brief](WORKFLOW.md#plan-only). |
| "where are we", "status" | It reports the task's status and a summary of the handoff. |
| "ready for review", "review it" | It verifies if needed, runs an independent review, and continues to acceptance and `ready` if the review is clean. |
| "run acceptance", "UAT", "try it as a user" | It runs user acceptance and moves the task to `ready` on a pass or a skip. |
| "accept it", "looks good", "mark it done" | It takes the task to `ready`, going through any missing verification, review and acceptance first. |
| "send it back", "needs changes", "reopen" | It returns the task to `in-progress` and records why. |
| "open a PR" | It pushes the branch, opens the pull request, and moves the task to `in-pr`. |
| "address the feedback", "fix the PR comments" | It fixes the open PR feedback, takes the change through checks and acceptance, and pushes it. |
| "merge it", "merge when green" | It squash-merges once the checks allow. |
| "ship it" | It commits, opens the PR, merges when the checks allow, and cleans up, stopping only on a failure. |
| "how long", "budget", "are we over" | It reports elapsed time against the budget, and tokens used as approximate. |
| "extend the budget", "give it another hour" | It raises the budget and commits the brief. |
| "let it finish" | It stops asking at 100% for the current budget. |
| "stop it" | It stops the running agent or check; the task stays `in-progress`. |
| "drop it", "abandon" | It abandons the task, asking first whether to stop a running agent. |
| "clean up" | It removes the worktrees, local branches and local state of finished tasks. |
| "set up the harness", "check the harness setup", "upgrade the harness" | It adopts, reports on, or upgrades the harness in the project. |

## Project rules and feedback

Keep project-specific rules outside the `AGENTS.md` harness markers, preferably under `## Project rules`, linking to `docs/ARCHITECTURE.md` instead of copying its contents.
Only when `init` creates an absent `AGENTS.md` does it add one empty project-rules section after the end marker.
Existing files receive no project-rules scaffold.
Repeated `init` leaves existing managed content unchanged; `upgrade` replaces managed content and preserves outside text byte for byte.
If the managed block differs, `doctor` warns that `upgrade` replaces it and advises moving project-specific rules outside first.
This read-only advisory neither classifies custom content nor changes the exit-status rules.

`/feedback` creates and preserves a local draft at `feedback/pending/<id>.md` in the current repository checkout/worktree, including when invoked from a subdirectory.
Drafts are not automatically Git-ignored; there are no automatic commits, uploads, or issues.
Optional submission targets only `https://github.com/iarekk/agent-harness`, not the current project's origin or an enterprise host.
The skill shows the exact sanitized issue title and body, destination, active `gh` login, and host `github.com`, then waits for fresh explicit approval of that exact submission, even in YOLO mode.
Tool permission, initial invocation, general consent, silence, and prior approval are not submission approval.
It rechecks the identity before issue creation; an identity change requires a new preview and approval, and it never switches accounts automatically.
Only generic feedback is sent, never raw project data, code, paths, names, or secrets.
Cancellation, unavailable authentication, or submission failure leaves the draft intact and produces no claim of success; success returns the issue URL.

## Glossary

- **Acceptance**: the `in-uat` step, where the acceptance role or a person tries the reviewed change as a user and records `passed`, `failed` or `skipped` with `task uat`.
- **Carried-forward pass**: a supported unaffected criterion/scenario/step with source commit, source engine and fingerprint, observation or retained artifact reference, and one-line unaffected rationale, not current engine evidence.
- **Dependency closure**: the failed or changed steps and every scenario/step whose prerequisites, runtime state, shared code, or expectations depend on them.
- **Approval**: a `- Approved: <category> by ...` line in the brief's "Risk and approvals" section, written by `task approve` on your explicit agreement.
- **Brief**: the task's `BRIEF.md`, the agreed goal, scope, acceptance criteria and decisions, committed on the task branch.
- **Budget**: an advisory time or token limit for a task; the watchdog warns at 80% and asks at 100%, and it never blocks a transition.
- **Coordinator**: the default agent in your Copilot session, which runs the engine and skills and hands work to the roles.
- **Disposition**: the review outcome recorded in the handoff, bound to the engine version and fingerprint of the evidence that was reviewed.
- **Engine**: the stdlib Python CLI, vendored into each project as `.harness/harness.py`, which owns statuses, evidence and gates.
- **Evidence**: the local result of the last `verify --task`, valid only while the fingerprint of the project files is unchanged.
- **Fingerprint**: a hash of the project's tracked and non-ignored untracked files, excluding the task's own documents and local state.
- **Focused checks**: the targeted tests the implementer runs; they never count as task evidence.
- **Gate**: a condition the engine checks before a status change, such as passing evidence, a clean tree, acceptance, approvals or the version step.
- **Handoff**: the task's `HANDOFF.md`, recording changes, check results, the review disposition, acceptance and time used, committed on the task branch.
- **High-risk category**: one of `auth`, `payments`, `data-deletion`, `secrets`, `migrations`, `production-config` or `major-version`, which needs your explicit approval.
- **Managed block**: the part of `AGENTS.md` between the `agent-harness` markers, written by `init` and refreshed by `upgrade`; text outside it is yours.
- **Primary checkout**: the project's main clone, which holds the local state that every worktree shares.
- **Profile**: the stack preset `init` uses for the first checks: `generic`, `python`, `elixir`, `dotnet` or `haskell`.
- **Review patch**: the single patch file `review patch` writes so the read-only reviewer can see the whole change.
- **Role**: one of the four agents: planner, implementer, reviewer and acceptance.
- **Status**: where a task is in its lifecycle, from `planned` to `merged` or `abandoned`.
- **Track**: `small` or `feature`, chosen by whether the task needs a lasting design or rollout decision.
- **Watchdog**: the coordinator's scheduled check on a running task's budget and progress.
- **Worktree**: the task's own Git checkout on its own branch, next to the primary checkout.

## Acceptance rerun reference

`harness:uat` owns the workflow-level ledger in `HANDOFF.md`, with detailed artifacts in ignored task state.
After correcting only a failed acceptance command, rerun the failed step and dependent steps only with demonstrated independence; otherwise expand to affected scenarios or the relevant suite.
Failed, unexecuted, or unsupported steps never become carried-forward passes.
Each carried-forward criterion/scenario/step needs its source commit, source engine and fingerprint, observation or retained artifact reference, and one-line unaffected rationale validated against the reviewed diff.
Missing provenance, changed prerequisites or runtime state, changed expectations, or unbounded shared-code impact expands coverage to the affected dependency closure.
When that closure cannot be established, rerun the relevant acceptance suite fully.

Require current passing verification and an applicable independent review disposition (or the existing justified small PR-fix exception) on the corrected committed snapshot.
Record a new aggregate outcome through `task uat`; never relabel an old acceptance record.
Every criterion needs an executed or valid carried-forward pass for an aggregate pass.
Handoffs and public verification summaries distinguish executed, carried-forward, failed, and not-run evidence with limitations and preserve earlier failures as history.
No evidence schema, fingerprint, lifecycle gate, or verification retry contract changes.

Concurrent scenarios require project-documented safe isolation and available separate disposable runtimes.
Report attributable results, start/end times and overlapping execution intervals, wall time, and summed scenario execution durations.
A live isolated concurrency check must demonstrate wall time below the sum, or be reported as not run with its limitation.
Otherwise run sequentially and record why.

The generated UAT starter prompts for user-surface coverage, automated-test references, dependencies, isolation, owner-declared maturity, and allowed lighter acceptance.
Only an owner-authored pre-production policy can allow a single scoped pass without bypassing criteria or gates.
Agents must not infer or change maturity; only the owner can declare production.
Unknown maturity uses conservative coverage, and existing adopters' UAT documents are never overwritten.
Before delegation at the existing 80% threshold or when estimated cost exceeds remaining budget, present scope, estimated cost or unknown, carry-forward rationale, and applicable choices per `harness:uat`.
Never silently skip coverage, extend budgets, or stop execution.
Shipping retains required CI, approvals, current-head validation, and protected squash merging.
See [ADR 0011](adr/0011-scope-acceptance-reruns-with-provenance.md).
Skills and agents take effect after merge and `/skills reload`; no state migration is needed.

## Device acceptance reference

Briefs on both tracks require a proof level (automated test, device-only check, or document inspection), evidence source per criterion, and explicit Device gate naming residual observations or None.
The Budget line stays first under Goal and scope.
Prefer named automated UI tests and verified-snapshot artifacts; None or a missing gate authorizes no device calls.
Implementers must not run duplicate acceptance preflights; authorized focused device work reports purpose, snapshot/build identity, actions, and observations but does not automatically qualify as acceptance.
Reviewers flag newly duplicated device coverage as non-blocking waste while retaining blockers for missing criterion support under the approved contract.

Before every delegation, estimate actions and dumps from scenario steps including setup/probes and edge/error cases, or explain unknowns, and pass estimates and scenario-specific numeric action/dump limits to acceptance.
No universal caps or invented conversions to tokens or minutes apply; existing 80% warnings and owner budget decisions remain intact.
Prefer safe disposable emulator snapshots after checking snapshot/build identity, starting state, prerequisites, and isolation.
Unknown identity does not justify reuse.
Search expected observations instead of retaining full dumps, use screenshots only on failure or explicitly approved visual criteria, and batch compatible actions without dropping coverage.
In one summary ledger record criterion support, planned/actual actions, dumps, artifact counts/references, limits, and overruns with reasons.
Each device interaction counts as an action, including dump requests; shared setup is counted once and referenced.
Limits are advisory: never silently stop execution or remove coverage.
ADR 0011 review/evidence binding, provenance, dependency closure, historical failures, aggregate `task uat`, isolation, conservative unknown maturity, and owner-only lighter acceptance remain unchanged.
So do CI, retry rules, approvals, and merge-head validation; no new engine parsing or gates are added.

See [ADR 0012](adr/0012-keep-device-acceptance-residual-and-observable.md) and [UAT](UAT.md) for the synthetic ledger rehearsal, independent duplicate-step reviewer rehearsal, and post-reload mobile trial.
Release engine/plugin together at 0.17.0; merge into the loaded plugin checkout's `main` and `/skills reload` before live use.
Existing adopter UAT documents are never overwritten.
Static checks do not establish observed role behavior or performance, and the mobile trial is follow-up validation, not a release prerequisite.

## Troubleshooting

The engine prints a refusal as `harness: <message>` and exits 2; `version check` exits 1 when the version gate fails, and a check that times out is reported by `verify` on its own line.
The engine message column quotes the fixed part of each message as it appears in the engine source.

| Symptom | Engine message | What to do |
| --- | --- | --- |
| `verify` or `doctor` fails right after `init`. | `configure at least one check before verifying` | The `generic` profile starts with no checks; add a real one to `harness.json`. |
| `init` refuses in a repository with several stacks. | `Multiple stacks detected; choose --profile explicitly` | Rerun with `--profile`, usually `generic`, and add a check for each part. |
| `init --profile` refuses after adoption. | `exists; edit project checks directly to change profiles` | Edit the checks in `harness.json` instead of rerunning `init`. |
| `worktree new` refuses. | `Commit or stash pending changes, or choose an explicit --base` | Commit the adoption files or other changes first; in a repository with no commits at all, Git reports `fatal: Needed a single revision`, so make an initial commit. |
| `task status in-review` refuses. | `Run verify --task` or `Passing evidence is missing or stale; rerun verify --task` | Run `verify --task`, fix any failing check, and retry the transition. |
| A status change is refused outright. | `Not a valid transition` | Follow the arrows in [the workflow](WORKFLOW.md#task-statuses); for example, go through `in-uat` to reach `ready`. |
| `in-uat`, `ready` or `in-pr` refuses with changes in the worktree. | `Commit the task work on` | Commit the task work on its branch, or remove stray files, then retry. |
| `ready` refuses from `in-uat`. | `Record the acceptance result first` | Run acceptance and record it with `task uat`. |
| `ready` refuses from `in-uat` after files changed and were verified again. | `The acceptance result is stale` | Return to `in-progress` and repeat verification, review and acceptance. |
| `in-pr` refuses from `ready` with no current acceptance. | `is missing or stale and task uat runs only in in-uat` | Return to `in-progress` and repeat verification, review and acceptance. |
| `ready` or `in-pr` refuses naming a category and paths. | `need a recorded approval in the committed brief` | Decide whether you agree to that category; only on your explicit yes does the coordinator run `task approve`, commit the brief, and retry. |
| `ready`, `in-pr` or `version check` refuses a missing bump. | `need a version bump from` | Return to `in-progress`, bump the version by the level the brief states, and repeat verification, review and acceptance. |
| A task command outside a task worktree refuses. | `is not a task branch; name the task or switch to its worktree` | Run it from the task's worktree, or pass the task id. |
| `upgrade` refuses. | `Finish or abandon active tasks before upgrading` | Finish or abandon the listed tasks, then upgrade on its own branch. |
| `worktree new` asks for a branch owner. | `Set your branch owner once: git config --global harness.user <github-login>` | Run that command with your GitHub login. |
| A check is stopped. | `timed out after` | Find out why the check hangs or is slow; don't raise `timeout_seconds` just to get past it. |
| `init` refuses in this repository. | `The harness source repo is already configured; run init in a project repo` | Run `init` from the project you're adopting, not from the harness checkout. |
