# Brief

## Goal and scope

- Budget: 210 minutes, unlimited tokens

The coordinator turns the advisory budgets from 0.10.0 into a working loop. `harness:start` offers a time budget when the task opens, and `harness:start` and `harness:task` pass the budget to the engine. `harness` runs the implementer in the background and watches it with a self-paced watchdog. The watchdog warns the user at 80% of a budget, asks the user what to do at 100%, and reports suspected stalls. It never stops an agent without the user's agreement. Each handoff records time and approximate token usage in a fixed format, and later estimates are built from those records. The only engine change is the `HANDOFF.md` stub. Engine and plugin version 0.11.0 (minor): skills, agents and the handoff stub gain behaviour, and nothing is removed or renamed.

In scope:
- **`skills/start/SKILL.md`: offering a budget.**
  - After the brief is approved and before `task new`, offer `1h`, `2h`, `3h`, or `estimate`. Accept a whole number of minutes or `unlimited` too. Recommend the estimate.
  - Tokens default to `unlimited`. Ask about a token budget only if the user raises one.
  - Always pass both flags to `task new`, for example `--time-budget 120 --token-budget unlimited`.
  - The rewritten brief must keep `- Budget: …` as the first line of `## Goal and scope`. If the line is missing after the rewrite, run `task budget --time <M> --tokens <N|unlimited>` before the brief commit.
  - The estimate rule is in criterion 2.
- **`skills/harness/SKILL.md`: background implementer and watchdog.**
  - Start `harness:implementer` as a background subagent, then run a self-paced watchdog using the Copilot CLI's scheduled-prompt capability.
  - Wake cadence: every 600 s by default; every 120 s while `task show` reports a non-null `progress` (a check is running); never later than the next 80% or 100% threshold of a set budget.
  - On each wake, read the subagent's status, elapsed time and tool-call count; `task show` (`status`, `progress`, `elapsed_seconds`, `budget`, `over_time`); and approximate tokens used (see below).
  - Thresholds, stall rules and stop rules are in criteria 4–7.
  - If background subagents or scheduled prompts aren't available, run the implementer in the foreground, apply the same threshold checks at each step boundary, and tell the user once that live watching is off.
- **Tokens.** Sum the token usage recorded in the session store since the task's first `in-progress` entry in `history`, including subagent usage where the store records it. Always call the figure approximate, for example "about 412,000 tokens (approximate)". If usage can't be read, say "tokens: unknown" and skip token thresholds. Never guess a number.
- **`agents/implementer.agent.md`: timed-out checks.** If a `verify --task` check times out (exit code 124, `timed out after`), the implementer reruns `verify --task` at most once. If it times out again, it stops and reports the check's name; the elapsed time, quiet time and load from the timeout line; and that it didn't retry again. It never raises `timeout_seconds`, never edits checks to get past a timeout, and never retries more than once.
- **`## Time and usage` in `HANDOFF.md`.** The engine's `task new` stub ends with this heading. The coordinator fills it in during acceptance, before `task status ready`, in the format of criterion 8.
- **Other skills and agents.**
  - `skills/task/SKILL.md`: map budget phrases to commands, and describe the 100% choices.
  - `skills/verify/SKILL.md`: the 120 s wake while a check runs, and the retry-once rule.
  - `agents/planner.agent.md`: report the track and the acceptance-criteria count, which feed the estimate. The planner doesn't propose minutes.
  - `skills/uat/SKILL.md`: fill in `## Time and usage` before `ready`.
- **Docs.** `docs/ARCHITECTURE.md` ("Budgets and watchdog" paragraph, plus the new stub section); `docs/CONCEPTS.md` (budget offer, watchdog, 80% and 100% prompts in "Drive the loop from one Copilot window"); a new `docs/adr/0009-budgets-and-watchdog.md`; a human-run `docs/UAT.md` scenario.
- **Tests** for the stub change, and the **version bump** in `engine/harness.py` and `plugin.json`.

Out of scope:
- Engine-side token tracking, load in the `progress` record, new `task show` fields, and any engine gate, refusal or exit code based on budgets.
- Stopping an agent or a check automatically, for any reason.
- Hooks, external services, or anything that runs outside the user's Copilot session.
- Changing `heartbeat_seconds`, `timeout_seconds` defaults, or how `verify` handles timeouts.
- Backfilling `## Time and usage` into past handoffs.
- Changes to `harness:reviewer`, `harness:acceptance`, `harness:pr`, the managed `AGENTS.md` block, or `task list` output.

## Acceptance criteria

1. **Handoff stub.** `task new demo --title Demo` writes a `HANDOFF.md` whose bytes are exactly `# Handoff\n\n## Changes and evidence\n\n## Review and disposition\n\n## User acceptance\n\n## Time and usage\n`. A unit test asserts these bytes. Editing the section doesn't stale evidence, because task documents are outside the fingerprint.
2. **Start skill: budget offer and estimate.** `skills/start/SKILL.md` offers `1h`, `2h`, `3h`, `estimate`, a custom number of minutes, or `unlimited`, and says tokens default to `unlimited`. It states this estimate rule and shows the basis to the user:
   - **n**: the number of top-level numbered items under `## Acceptance criteria` in the approved brief.
   - **Samples**: every `.harness/tasks/*/HANDOFF.md` in the worktree whose `## Time and usage` section has a `- Track:` line with the same track and a parseable `- Elapsed: <M> minutes` line. Each sample gives a rate of M divided by its criteria count.
   - **Rate**: with 3 or more samples, the median sample rate; otherwise 10 minutes per criterion for `small` and 15 for `feature`.
   - **Estimate**: rate × n, rounded up to a multiple of 30 minutes, at least 30.
   - **Worked example in the skill**: a `feature` brief with 11 criteria and no samples gives `Estimate: 180 minutes (15 min × 11 criteria, default rate; 0 past samples)`.
3. **Budget in the task record and brief.** The start skill passes the chosen values to `task new` as `--time-budget <minutes|unlimited> --token-budget <n|unlimited>`, requires the committed brief to contain the matching `- Budget:` line as the first line of `## Goal and scope`, and restores it with `task budget` if the rewrite dropped it. In a throwaway project, a task opened with `2h` shows `"budget": {"minutes": 120, "tokens": null}` in `task show`, and its brief contains `- Budget: 120 minutes, unlimited tokens`.
4. **Harness skill: watchdog cadence and thresholds.** `skills/harness/SKILL.md` specifies:
   - **Cadence:** a background implementer, the 600 s and 120 s wakes, and the next-threshold cap.
   - **Each wake reads:** the subagent's status, elapsed time and tool-call count, plus `task show` (`status`, `progress`, `elapsed_seconds`, `budget`, `over_time`).
   - **At 80%:** one warning per budget value, separately for time and tokens, for example `Time: 96 of 120 minutes (80%)` or `Tokens: about 160,000 of 200,000 (approximate, 80%)`.
   - **At 100%:** the coordinator tells the running agent to wrap up and offers the user three choices:
     - **extend**: run `task budget --time <M>` or `--tokens <N>` on the task branch, then commit only `.harness/tasks/<id>/BRIEF.md` with message `Budget: <line>`.
     - **let it finish**: no further 100% prompts for this budget value; stall checks continue.
     - **stop**: only on the user's explicit yes, stop the subagent, record it under `- Overruns:` and leave the task `in-progress`.
   - After an extension, both thresholds apply again against the new value.
   - When `elapsed_seconds` is `null`, time thresholds are skipped and the warning says elapsed time is unknown.
5. **Stall detection.** The harness skill reports a suspected stall to the user, with the readings that triggered it, when any of these holds:
   - **(a)** A running subagent's tool-call count is unchanged across two consecutive wakes.
   - **(b)** `progress.stale` is `true`.
   - **(c)** A check has been quiet for at least 5 × `heartbeat_seconds` while the 1-minute load is at least the CPU count. Quiet time is now minus `last_output`, or minus `started` when `last_output` is null. The coordinator reads load and CPU count with the same Python that runs the engine; where load is unavailable, rule (c) is skipped.

   Each stall report names the rule and offers to wait, nudge the agent, or stop it. Stopping still needs the user's explicit agreement.
6. **Never stop without agreement.** The harness, task and verify skills each say that no agent or check is stopped without the user's explicit agreement, including on stalls and overruns. No wording in `skills/` or `agents/` tells the coordinator to stop or end an agent or check automatically without that condition.
7. **Ending the schedule.** The watchdog cancels its schedule on the first wake, or the first coordinator step, where `task show` reports a status outside `in-progress`, `in-review` and `in-uat`, and when the user abandons the task. The skill says so explicitly.
8. **Recording time and usage.** `skills/uat/SKILL.md` and `skills/harness/SKILL.md` have the coordinator fill in `## Time and usage` before `task status ready` in exactly this format:

   ```
   - Track: <small|feature>, <n> acceptance criteria
   - Elapsed: <round(elapsed_seconds/60)> minutes
   - Tokens: about <N> (approximate)        # or: - Tokens: unknown
   - Budget: <same text as the brief's Budget line, without "- Budget: ">
   - Overruns: none                          # or one entry per event, e.g. time 120 -> 180 minutes at 121 minutes (extended)
   ```

   This task's own `HANDOFF.md` ends with a section in that format.
9. **Implementer retries a timed-out check once.** `agents/implementer.agent.md` contains the retry-once rule from scope: one rerun, then stop and report the check name, elapsed time, quiet time and load. It says not to raise `timeout_seconds` or edit checks, and contains no stack-specific command.
10. **Task, verify and planner instructions.**
    - `skills/task/SKILL.md` has rows for "how long"/"budget" (`task show` elapsed against budget, tokens approximate); "extend the budget"/"give it another hour" (`task budget` plus a commit of the brief only); "let it finish"; and "stop it" (only on the user's word).
    - `skills/verify/SKILL.md` mentions the 120 s wake while a check runs and the retry-once rule.
    - `agents/planner.agent.md` asks the planner to report the track and the acceptance-criteria count.
11. **Architecture, concepts and ADR.**
    - `docs/ARCHITECTURE.md` describes in one paragraph the watchdog (coordinator-side, advisory, cadence, thresholds, stall rules, never stopping without agreement), tokens as approximate and from the session store, and the stub's `## Time and usage`.
    - `docs/CONCEPTS.md` mentions the budget offer and the 80% and 100% prompts in the Copilot loop.
    - `docs/adr/0009-budgets-and-watchdog.md` follows the existing ADR format (Status, Decision, reasons, rejected alternatives, cost).
12. **Human UAT scenario.** `docs/UAT.md` has a scenario "Watch an agent against its budget", marked as run by a human in Copilot with the plugin loaded. Its Given/When/Then steps cover: the budget offer and the estimate's basis; an 80% warning and a 100% prompt on a 5-minute budget; an extension that writes a committed `- Budget:` line; a 120 s wake during a slow check; a stall report from a stale `progress` record (by force-stopping `verify`); one retry after a check timeout, then a report; no further wakes after the task is abandoned; and a filled-in `## Time and usage`. The scenario says which steps can't be automated and why, and contains no local paths.
13. **Tests and version.** Existing tests pass on Python 3.10 and on the current 3.x. `version check` reports `0.10.0 -> 0.11.0 (minor)`. The engine `VERSION` and `plugin.json` agree.

## Risk and approvals

None.

## Design and rollout

- **The watchdog lives in the coordinator's skill, not the engine.** Why: subagent status, tool-call counts, session token usage and scheduled prompts exist only inside the Copilot session, and the engine has no Copilot dependency. The engine keeps reporting only `elapsed_seconds`, `over_time` and `progress`. Rejected: an engine daemon or hook, which would need a background process and break "no hooks, external services, or automatic remote actions".
- **Budgets stay advisory, and stopping needs the user's agreement.** Why: an overrun usually means the estimate was wrong, not the work; only the user can weigh sunk time against finishing. Rejected: an automatic stop at 100% or after a stall, which could lose uncommitted work. Recorded in ADR 0009, because it constrains every later watchdog change.
- **Fixed cadence of 600 s, or 120 s while a check runs, capped at the next threshold.** Why: a 10-minute wake costs little context during long edits, checks are where hangs happen, and the cap keeps warnings on time for short budgets. Rejected: a fixed short interval, which spends tokens on idle wakes.
- **Stall rules are signals, not verdicts.** An unchanged tool-call count across two wakes is cheap and stack-neutral; a stale `progress` record already means `verify` died; quiet time under high load points to starvation rather than a hang. The thresholds (5 × `heartbeat_seconds` quiet, load at or above the CPU count) are chosen so a normal quiet test run on an idle machine doesn't trigger. Rejected: adding load to the engine's `progress` record, an engine change beyond this task. The coordinator reads load with the Python that already runs the engine, so no stack-specific command goes into prompts.
- **Tokens come from the session store and are always labelled approximate.** Why: usage records may not be complete or attributed per task, and the engine doesn't track tokens. Without usage data the coordinator reports "unknown" rather than estimating.
- **The estimate rule is fixed in the skill and fed by a fixed `## Time and usage` format.** Why: a parseable record turns past handoffs into data without a new engine file, and the median per-criterion rate resists outliers. Default rates of 10 and 15 minutes per criterion apply until 3 samples exist for a track. Rejected: an engine `estimate` command, which isn't needed yet; free-form handoff notes, which can't be parsed.
- **`harness:start` always passes both flags, even `unlimited`,** so every new brief carries a `- Budget:` line and its PR shows the budget. Rejected: writing the line only when a limit is set, which hides whether anyone chose a budget.
- **Retry a timed-out check once.** Why: a single timeout is often load or a flaky dependency; a second one is a signal for the user. Rejected: unlimited retries, which hide hangs; no retry, which escalates noise.
- **Only the handoff stub changes in the engine.** The managed `AGENTS.md` block is unchanged, so `upgrade` doesn't mark adopters' blocks as outdated.
- **Copilot CLI capabilities relied on (confirmed before planning):** scheduled prompts can re-arm themselves with a variable delay and be cancelled; the coordinator can read a background subagent's status, elapsed time and tool-call count and send it a message; the session store records per-call token usage with timestamps. The documented fallback (foreground implementer with checks at step boundaries; "tokens: unknown") covers environments without them.
- **Rollout:** minor bump to 0.11.0 for the engine and `plugin.json`. Adopters get the new stub through `upgrade`, and the skills after merge and `/skills reload`. Existing handoffs without `## Time and usage` are simply not samples; no migration is needed.
- **Acceptance:** the acceptance role runs criterion 1 in a throwaway project and reads the skills and agents against criteria 2–12. The installed plugin loads skills from the primary checkout, so the human-run scenario can only run after merge and `/skills reload`; acceptance before merge is recorded as `skipped` for that scenario with this reason, and the user runs it after merge.
