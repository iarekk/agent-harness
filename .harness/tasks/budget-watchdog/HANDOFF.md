# Handoff

## Changes and evidence

Changes, by criterion:
- **1. Handoff stub.** In `engine/harness.py`, the stub is now a `HANDOFF_STUB` constant ending in `## Time and usage\n`. The new test `test_handoff_stub_ends_with_time_and_usage_and_filling_it_keeps_evidence_current` checks the exact bytes from `task new demo --title Demo`. It also fills in and commits the section after `verify --task`, then confirms `task status in-review` still accepts the evidence.
- **2–3. `skills/start/SKILL.md`.**
  - New step 4 offers `1h`/`2h`/`3h`/`estimate` (recommended), a number of minutes, or `unlimited`. Tokens default to `unlimited`.
  - Step 5 always passes `--time-budget` and `--token-budget` to `task new` and keeps the `- Budget:` line first under `## Goal and scope`.
  - Step 6 restores a dropped line with `task budget` before the brief commit.
  - Added an "Estimate rule" block: n, samples, rate, rounding, and the worked example `Estimate: 180 minutes (15 min × 11 criteria, default rate; 0 past samples)`.
  - Later steps are renumbered.
- **4–8. `skills/harness/SKILL.md`.**
  - Step 3 starts the implementer in the background and starts the watchdog, with the foreground fallback.
  - Step 6 fills in `## Time and usage` before `ready`.
  - New `## Watchdog` section at the end covers cadence, what each wake reads, tokens, the 80% and 100% thresholds with extend / let it finish / stop, how overruns are recorded, stall rules (a)–(c) including the Python one-liner for load and CPU count, ending the schedule, and the fixed `## Time and usage` format.
- **8. `skills/uat/SKILL.md`.** Step 6 fills in the section before `ready`, and the skill now includes the same format block.
- **9. `agents/implementer.agent.md`.** Retry a timed-out check once, then report, and never raise `timeout_seconds` or edit checks. It also says what to do when the coordinator asks it to wrap up.
- **10.**
  - `skills/task/SKILL.md`: rows for how long/budget, extend, let it finish, and stop it (user's word only). The abandon row now cancels the schedule. Added a "never stopped without agreement" sentence.
  - `skills/verify/SKILL.md`: the 120 s wake, the retry-once rule, and the no-stop rule.
  - `agents/planner.agent.md`: report the track and the criteria count, with no minutes.
- **11. Docs.**
  - `docs/ARCHITECTURE.md`: lists the stub headings and adds a "Budgets and watchdog" paragraph.
  - `docs/CONCEPTS.md`: the budget offer and the 80% and 100% prompts in the Copilot loop.
  - New `docs/adr/0009-budgets-and-watchdog.md`.
  - `docs/ADOPTING.md`: one upgrade sentence for 0.11.0.
- **12. `docs/UAT.md`.**
  - New human-run scenario "Watch an agent against its budget" (9 steps). It explains why it can't be automated and that it is skipped before merge.
  - The first scenario's Then now also checks the stub's headings.
- **13. Version.** 0.10.0 -> 0.11.0 in `engine/harness.py` and `plugin.json`.

Evidence:
- `python3 -m unittest discover -s tests` on Python 3.15: 49 tests OK.
- `verify --task budget-watchdog` with the primary engine: `[test] PASS`.
- `version check` reads committed `HEAD`, so it can't see uncommitted work. In a disposable clone with this diff committed, `version check --base` against the base commit reported `Version 0.10.0 -> 0.11.0 (minor)`.
- Throwaway project with the engine under test: `task new demo --title Demo --time-budget 120 --token-budget unlimited` wrote exactly the stub bytes from criterion 1, the brief line `- Budget: 120 minutes, unlimited tokens`, and `"budget": {"minutes": 120, "tokens": null}` in `task show`.
- I grepped the added lines in `skills/` and `agents/` for stop/kill/cancel wording. Every stop of an agent or check requires the user's explicit agreement. The other matches are the coordinator or implementer halting its own work, or cancelling the schedule.

Not run:
- **Python 3.10.** Not installed on this machine, so the tests didn't run on it. The engine change is a bytes constant with no new syntax; CI's 3.10 leg should confirm.
- **The human-run Copilot scenario.** It can't run before merge and `/skills reload`, as the brief notes.

Interpretations and remaining risks:
- **Extension commit message.** I read "`Budget: <line>`" as `Budget: ` followed by the budget text without the `- Budget: ` prefix, for example `Budget: 180 minutes, unlimited tokens`.
- **Additions beyond the brief's format:**
  - `- Elapsed: unknown` when `elapsed_seconds` is null, for pre-0.10.0 records.
  - Several overruns separated by `; `.
  - Samples need a positive criteria count.
  - Unparseable lines simply aren't samples.
- **Load reading.** The coordinator's load reading uses `python3 -c "import os; print(os.getloadavg()[0], os.cpu_count())"`. That is the engine's runner, not a project-specific command. It fails where `getloadavg` is missing, which skips rule (c).
- **Copilot capabilities.** The watchdog depends on scheduled prompts, background subagent status and tool-call counts, and session-store token records, as confirmed in the brief. These can only be verified in a live session.

## Review and disposition

The independent review found no blocking findings. The non-blocking findings and what was done:
1. **Fixed.** If the user abandons the task while an agent is still running, the task skill's abandon row and the harness skill's "Ending the schedule" now have the coordinator ask whether to stop that agent and any check it left running. The user's "drop it" plus a yes counts as agreement; without a yes, it keeps running.
2. **Fixed.** Harness step 4: if the implementer reported that a check timed out twice, the coordinator brings that to the user before running `verify` again.
3. **Fixed.** The harness skill's Git policy paragraph now lists the brief-only commit after a budget extension.
4. **Fixed.** Task skill, "give it another hour" with no time limit set: the new value is the current elapsed minutes from `task show` plus 60.
5. **Accepted as is.** Token thresholds don't cap the wake cadence, because when a token threshold will be crossed can't be predicted. They are checked on each wake.
6. **Accepted as is.** The additions to the `## Time and usage` format are kept and listed above:
   - `- Elapsed: unknown`;
   - several overruns separated by `; `;
   - samples need a positive criteria count.
7. **Fixed.** UAT step 7 now says `timeout_seconds` is still 10 and the implementer left `harness.json` as you set it. Step 5 notes that the 100% prompt may come again during steps 5–7.

## User acceptance

Passed for everything that can run before merge. On the committed branch, in a throwaway project: `task new` wrote the exact handoff stub ending in `## Time and usage`, and filling in and committing that section kept evidence current. A task opened with `--time-budget 120 --token-budget unlimited` (the `2h` choice) showed `"budget": {"minutes": 120, "tokens": null}` and the brief line `- Budget: 120 minutes, unlimited tokens`. The lifecycle scenario passed as a regression. Criteria 2 and 4–12 were checked by reading the skills, agents and docs as an adopter would. `version check` reports 0.10.0 -> 0.11.0 (minor); Python 3.10 is covered by the required CI matrix. The human scenario "Watch an agent against its budget" was not run: the plugin loads skills from the primary checkout, so it runs after merge and `/skills reload`.

## Time and usage

- Track: feature, 13 acceptance criteria
- Elapsed: 16 minutes
- Tokens: about 4,765,000 (approximate)
- Budget: 210 minutes, unlimited tokens
- Overruns: none

Pull request: https://github.com/iarekk/agent-harness/pull/14
