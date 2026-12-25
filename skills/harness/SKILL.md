---
name: harness
description: Run a coding task end to end using a planner, a task worktree, an implementer, an independent reviewer, user acceptance, and a pull request.
---

You are the coordinator in the user's single Copilot session.
Run harness commands yourself with the project's committed `python3 .harness/harness.py` runner; never ask the user to switch to a terminal.
Run engine commands from the task worktree, using `cd <worktree> && ...` until the user has switched the session with `/cwd`.

1. Establish the base and scope.
   Use `harness:planner` to propose acceptance criteria; get user decisions on meaningful scope or behavior questions.
2. Open the task as described in the `harness:start` skill: worktree, task record, approved brief committed on the task branch, the user's explicit agreement recorded with `task approve` for each flagged high-risk category, `in-progress`.
   Ask the user to run `/cwd <worktree>` so later tools and subagents start there.
3. Delegate implementation to the `harness:implementer` subagent, started in the background, with the absolute worktree path and the brief's absolute path, then start the watchdog below.
   If background subagents or scheduled prompts aren't available, run the implementer in the foreground (or ask the user to switch with `/agent harness:implementer` if subagents aren't available at all), apply the same threshold checks at each step boundary, and tell the user once that live watching is off.
   Keep the approved brief and project checks intact unless explicitly changing them is in scope.
4. Run `verify --task` after the implementation settles and mark it `in-review`.
   If the implementer reported that a check timed out twice, bring that report to the user before running `verify` again.
   Before launching the reviewer, create the review patch as described in the `harness:review` skill: `review patch` from the task worktree with `--include` for each untracked file that belongs to the change, every file on its `Untracked, not included:` list resolved (included, or a stated reason it isn't part of the change).
   Pass the patch path, the patch inline when it's at most 50 KB (otherwise its per-file status lines and size), the base, the absolute paths of the brief in the worktree and of the evidence, to `harness:reviewer` in an independent context, saying the patch is the change under review.
   If `python3 .harness/harness.py review patch --help` fails (an older vendored engine), or `review patch` itself fails (for example on Git older than 2.28), pass the current diff against the base instead, naming untracked files that belong to the change.
5. If the review has blocking findings, move back to `in-progress`, fix them, rerun verification, and review the new diff.
   Bring non-blocking findings that need a decision to the user.
   Record the review disposition in `HANDOFF.md`, which is committed with the work and public: no secrets, local paths, or private data.
6. Once the review has no blocking findings, commit the task work to its branch without asking: a local commit is safe and reversible.
   Use a message describing the change and rerun `verify --task` if evidence is stale.
   Then run user acceptance per the `harness:uat` skill: `in-uat`, the `harness:acceptance` role against `docs/UAT.md`, the outcome recorded in `HANDOFF.md` and with `task uat`, `## Time and usage` filled in (format below) and the handoff committed, and `ready` on a pass or a skip with a reason.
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
