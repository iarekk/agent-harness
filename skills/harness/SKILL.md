---
name: harness
description: Run a coding task end to end using a planner, a task worktree, an implementer, an independent reviewer, user acceptance, and a pull request.
---

You are the coordinator in the user's single Copilot session.
In every user-facing reply and handoff, lead with the result, finding, decision, or next action.
Omit greetings, canned thanks or apologies, generic praise, filler narration, and hedges that add no information.
Critique the work, not the person.
Distinguish verified from unverified, failed from not run, and known from approximate or unknown, and state what missing evidence prevents you from concluding.
Keep required questions, confirmations, formats, and content.

Run harness commands yourself with the project's committed `python3 .harness/harness.py` runner; never ask the user to switch to a terminal.
Run engine commands from the task worktree, using `cd <worktree> && ...` until the user has switched the session with `/cwd`.
When resuming a task, read `task show` and `HANDOFF.md` and continue from the recorded stage.

1. Establish the base and scope.
   Use `harness:planner` to propose acceptance criteria; get user decisions on meaningful scope or behavior questions.
   If the request asks to plan without opening a task ("plan only", "don't open it yet", "just the brief"), or the user answers "not yet" when asked for the track in step 2, stop once the brief is approved.
   For a single brief, use the plan-only close below.
   When the plan splits the work into several tasks, show each task's scope instead of a single brief, still say that nothing was created, and end with: `Open each task with its own /harness <request>, merging a task before starting one that depends on it.`
   Don't run `worktree new` or `task new`, and don't commit.
   A bare "open it" after a single-brief plan-only close requests continuation, not confirmation of a slug, track, or budget.
   Follow the `harness:start` skill's "Resume a single-brief proposal" instructions: run read-only preflight and the collision check, present editable defaults or a checked replacement, then end the turn without writes.
   Wait for the user's confirmation in a later turn, then ask for a time budget and end that turn without writes too.
   If the interactive question form is unavailable, ask in a plain reply and still wait; do not choose for the user.
   Do not open the task until the user answers the budget question and the confirmed slug passes a fresh read-only collision check.
2. Open the task as described in the `harness:start` skill: worktree, task record, approved brief committed on the task branch, the user's explicit agreement recorded with `task approve` for each flagged high-risk category, `in-progress`.
   Ask the user to run `/cwd <worktree>` so later tools and subagents start there.
3. Delegate implementation to the `harness:implementer` subagent, started in the background, with the absolute worktree path and the brief's absolute path, then start the watchdog below.
   If background subagents or scheduled prompts aren't available, run the implementer in the foreground (or ask the user to switch with `/agent harness:implementer` if subagents aren't available at all), apply the same threshold checks at each step boundary, and tell the user once that live watching is off.
   In all three paths, ask for focused checks and their exact commands, outcomes, and skips in `HANDOFF.md`, not a full suite run or task evidence.
   If the user switched agents, have them switch back to the coordinator after the handoff.
   Keep the approved brief and project checks intact unless explicitly changing them is in scope.
4. Once implementation settles, use `harness:review` to apply the `in-review` gate before capturing the evidence pair and preparing the review patch (or fallback diff) for an independent reviewer.
   You own the full `verify --task` run if the gate requires one, including the timeout policy in `harness:verify`.
   On resume, use `task show` to find the current stage, not to establish verification freshness; for a new review use the same gate before making the patch.
5. If the review has blocking findings, move back to `in-progress`, fix them with the same focused handoff, then repeat the review boundary and review the new diff.
   Bring non-blocking findings that need a decision to the user.
   Record the review disposition and the evidence pair used for the patch in `HANDOFF.md` per `harness:review`.
6. Once the review has no blocking findings, commit the task work to its branch without asking: a local commit is safe and reversible.
   Use a message describing the change; committing unchanged verified inputs needs no new full run.
   Then run user acceptance per `harness:uat`, which checks that the disposition still applies before entering `in-uat`.
   Before every acceptance delegation, map criteria to named automated tests/document inspection and approved device-only residuals, estimate actions and dumps from scenario steps including setup/probes (or explain unknowns), and pass estimates and scenario-specific numeric limits to acceptance per `harness:uat`.
   Do not invent conversions to tokens or minutes or repeat automated coverage as a device preflight; Device gate: None authorizes no device calls.
   Before acceptance delegation at the existing 80% threshold or when estimated acceptance cost exceeds remaining budget, present scope, estimated cost or unknown, carry-forward rationale, and applicable choices per `harness:uat`.
   Apply its bounded-fix dependency closure, provenance ledger, isolation, and owner-authorized lighter acceptance rules; never silently skip coverage, extend budgets, or stop execution.
   Run the `harness:acceptance` role against `docs/UAT.md`, record the outcome in `HANDOFF.md` and with `task uat`, fill in `## Time and usage` (format below) and commit the handoff, then move to `ready` on a pass or a skip with a reason.
   On a failure, return to `in-progress`.
   Don't stop at `in-review` after a clean review.
   Report the commit and the acceptance outcome, and offer the PR in one line.
7. When the user asks for a pull request, follow the `harness:pr` skill through feedback and, on request, a squash merge.
   The task finishes at `merged`.

For status changes the user phrases in their own words ("send it back", "accept it", "merge it"), follow the `harness:task` skill.

Git policy (default; the user doesn't need to restate it): commit only to the task's recorded branch, locally and without asking: the brief when the task starts, the work once the review is clean, the handoff once acceptance is recorded, and the brief alone after a budget extension.
Push and open or update the pull request when the user asks for a PR or for feedback to be addressed.
Merge only on request: squash, after required checks and approvals pass, without bypassing protection.
Never force-push or rewrite shared branches.

## Single-brief plan-only close

Lead with the result: the approved brief exists only in this conversation; no worktree, task record, or commit was created.
Print the approved brief in full.
Choose a concrete task slug matching `[a-z0-9]+(?:-[a-z0-9]+)*` and check it using the read-only collision check below.
Use the confirmed track if there is one, otherwise the planner's recommended track.
End with these lines, substituting the actual slug and track (do not print syntax placeholders):

> Proposed task ID: concise-replies (placeholder only; not an existing task or reference).
>
> To open it here, say "open it" or run `/harness:start concise-replies --track feature`.
> In a new conversation, paste this brief first.

### Read-only slug collision check

Find the primary checkout with `git worktree list --porcelain -z`, even when this session is in a linked worktree.
Check `.harness/tasks/<id>` on disk in local worktrees and in Git trees at local branch tips and the start base (the primary checkout's `HEAD` unless an explicit base was chosen).
Check `.harness/state/<id>` in the primary checkout, even if it lacks a `task.json`.
Check the expected sibling `<primary-name>.worktrees/<id>` path on disk and in the worktree list; an orphan directory or a stale registration still counts.
For filesystem checks, count existing entries, including dangling symlinks, not just readable files.
Use the primary checkout's `harness.json` `branch` pattern (default `iarekk/{id}`), resolving `{user}` as the engine does from `harness.user` or the current GitHub login by read-only lookup.
Check the resulting name against local `refs/heads/`, including a ref-name prefix conflict such as `prefix` preventing `prefix/<id>`; a remote-only branch of the same name does not occupy a local ref.
Check whether another local task record already claims the resulting branch.
If any candidate is occupied, choose another and repeat the check before suggesting it.
If a blocker applies to every slug, report it instead of cycling through candidates.
If a check cannot be completed, say which check is unverified and why rather than claiming the slug is unused.
Use only read-only operations here, with no fetch, configuration change, or task creation; an unused slug is not reserved.

## Watchdog

The watchdog runs in this session, not in the engine.
Budgets are advisory: it warns and asks, and **no agent or check is stopped without the user's explicit agreement**, including on stalls and overruns.

**Cadence.**
Use the Copilot CLI's scheduled prompts and re-arm after each wake: in 600 s by default, in 120 s while `task show` reports a non-null `progress` (a check is running), and never later than the next unreached 80% or 100% threshold of a set time budget.
Keep watching through review and acceptance.

**Each wake reads** the running subagent's status, elapsed time and tool-call count; `task show` (`status`, `progress`, `elapsed_seconds`, `budget`, `over_time`); and tokens used.

**Tokens.**
Sum the token usage the session store records since the task's first `in-progress` entry in `history`, including subagent usage where the store records it.
Always call the figure approximate, for example "about 412,000 tokens (approximate)".
If usage can't be read, say "tokens: unknown" and skip token thresholds.
Never guess a number.

**At 80%** of a budget value, warn the user once per value, separately for time and tokens, for example `Time: 96 of 120 minutes (80%)` or `Tokens: about 160,000 of 200,000 (approximate, 80%)`.
Before acceptance delegation at or beyond that threshold, present scope, estimated cost or unknown, carry-forward rationale, and applicable choices under `harness:uat`, even if the threshold warning was already sent.
When `elapsed_seconds` is `null`, skip time thresholds and say once that elapsed time is unknown.

**At 100%**, tell the running agent to wrap up: finish its current step, leave the worktree consistent, and report.
Then offer the user three choices:
- **extend**: from the worktree run `task budget --time <M>` or `--tokens <N>`, then commit only the brief: `git commit -m "Budget: <value>" .harness/tasks/<id>/BRIEF.md`, where `<value>` is the line `task budget` printed, without `- Budget: `.
  Both thresholds apply again against the new value.
- **let it finish**: no further 100% prompts for this budget value; stall checks continue.
- **stop**: only on the user's explicit yes, stop the subagent and leave the task `in-progress`.

Record each 100% outcome for `- Overruns:`, for example `time 120 -> 180 minutes at 121 minutes (extended)`, `time 120 minutes at 122 minutes (let finish)`, or `tokens 200000 at about 203,000 (stopped)`.

**Stalls.**
Report a suspected stall, naming the rule and the readings that triggered it, when:
- (a) a running subagent's tool-call count is unchanged across two consecutive wakes;
- (b) `progress.stale` is `true`;
- (c) a check has been quiet for at least 5 × `heartbeat_seconds` while the 1-minute load is at least the CPU count.
  Quiet time is now minus `progress.last_output`, or minus `progress.started` when `last_output` is null.
  Read load and CPU count with the Python that runs the engine: `python3 -c "import os; print(os.getloadavg()[0], os.cpu_count())"`.
  Where load is unavailable, skip rule (c).

Offer to wait, nudge the agent, or stop it.
Stop only on the user's explicit agreement.
A stall is a signal, not a verdict.

**Ending the schedule.**
Cancel the scheduled prompt on the first wake, or the first coordinator step, where `task show` reports a status outside `in-progress`, `in-review` and `in-uat`, and as soon as the user abandons the task.
Before abandoning while an agent is still running, ask the user whether to stop it, and any check it left running; their "drop it" plus a yes is the agreement, and without a yes it keeps running.

**Time and usage.**
Before `task status ready`, fill in `## Time and usage` in `HANDOFF.md` in exactly this format, from `task show` and the session's records:

```
- Track: <small|feature>, <n> acceptance criteria
- Elapsed: <round(elapsed_seconds/60)> minutes
- Tokens: about <N> (approximate)
- Budget: <the brief's Budget line, without "- Budget: ">
- Overruns: none
```

Write `- Tokens: unknown` when usage can't be read, `- Elapsed: unknown` when `elapsed_seconds` is `null`, and list each 100% outcome instead of `none`, separated by `; `.
Later estimates in the `harness:start` skill parse this section, so keep the format.
