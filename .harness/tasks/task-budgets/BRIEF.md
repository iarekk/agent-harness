# Brief

## Goal and scope

Each task records when it changed status and can carry an advisory budget for time and tokens. `task show` reports how long the task has spent in active work and whether it is over its time budget. The engine never blocks on budgets. Engine and plugin version 0.10.0 (minor): the change adds behaviour and stays compatible with older task records.

In scope:
- `task.json` gets a `history` list of `{"status": <status>, "at": <UTC ISO-8601>}` entries. Times use the existing `utc_iso` format, for example `2026-12-24T10:05:00+00:00`, which `datetime.fromisoformat` parses on Python 3.10. `task new` writes the first entry, `planned`. Every successful `task status` transition adds one entry, including `merged` and `abandoned`. A refused transition adds nothing.
- `task.json` gets `budget: {"minutes": <int|null>, "tokens": <int|null>}`. `null` means unlimited. `task new` always writes this object, with both values null when no flag is given.
- `task new` accepts `--time-budget <minutes>` and `--token-budget <n>`.
- A new command, `task budget [id] [--time M] [--tokens N]`, sets or changes the budget. `id` defaults to the current task branch, as in `task show`. Each value is a positive integer or `unlimited`. An omitted flag keeps its current value. The command runs on the task branch only, like `task approve`, because it rewrites the committed brief. It prints the new budget line and `Commit .harness/tasks/<id>/BRIEF.md to record the budget`.
- `task show` adds:
  - `elapsed_seconds`: an integer count of the seconds spent in `in-progress`, `in-review` and `in-uat`, summed from `history`. An open interval counts up to now. Negative intervals from clock changes count as 0.
  - `over_time`: `elapsed_seconds > minutes * 60`. It appears only when `budget.minutes` is set.
  - `budget` normalised to `{"minutes": null, "tokens": null}` for records that lack it.
- The budget is also written as a `- Budget: …` line in the task's `BRIEF.md`, as the first line of the `## Goal and scope` section. Formats:
  - `- Budget: 90 minutes, 200000 tokens`
  - `- Budget: 90 minutes, unlimited tokens`
  - `- Budget: unlimited time, 200000 tokens`
  - `- Budget: unlimited`
  `task new` writes the line only when it gets a budget flag. `task budget` replaces an existing `- Budget: ` line in that section, or inserts one after the heading followed by a blank line.
- Older records keep working:
  - A record without `history` or `budget` is still valid for every command.
  - `task show` reports `elapsed_seconds: null` for it.
  - Its next transition starts `history` with that transition's entry, so elapsed time counts from then on.
- Tests, `docs/ARCHITECTURE.md`, `docs/ADOPTING.md` (upgrade note about older records), `docs/CONCEPTS.md` (one optional `--time-budget` mention in the by-hand loop), a `docs/UAT.md` scenario, and the version bump in `engine/harness.py` and `plugin.json`.

Out of scope:
- Tracking token usage, or reporting tokens used against the token budget. The skills/watchdog PR does that; the engine only stores the token budget.
- Any refusal, warning exit code or gate based on budgets.
- Recording budget changes in `history`.
- Skill and agent changes, including passing budget flags from `harness:start`.
- `task list` output.
- A new ADR.

## Acceptance criteria

1. `task new demo --title Demo --time-budget 90` writes `task.json` with:
   - `"budget": {"minutes": 90, "tokens": null}`
   - `"history": [{"status": "planned", "at": "<UTC ISO-8601>"}]`

   `BRIEF.md` then contains `## Goal and scope`, a blank line, then `- Budget: 90 minutes, unlimited tokens`. Without budget flags, `budget` is `{"minutes": null, "tokens": null}` and the brief has no `- Budget:` line.
2. After `task status in-progress` and `task status abandoned`, `history` has three entries in order (`planned`, `in-progress`, `abandoned`), each with a UTC timestamp no earlier than the one before. A refused transition (for example `in-progress -> ready`) leaves `history` unchanged.
3. Take a record whose history is:
   - `planned` 10:00:00
   - `in-progress` 10:05:00
   - `in-review` 10:35:00
   - `in-progress` 10:40:00
   - `in-review` 10:50:00
   - `in-uat` 10:55:00
   - `ready` 11:00:00

   `task show` reports `"elapsed_seconds": 3300`. That is 55 minutes; `planned` and the trailing `ready` don't count, so the result doesn't depend on the current time. With `budget.minutes` 50 it reports `"over_time": true`; with 60, `"over_time": false`; with `null`, there is no `over_time` key.
4. When a record's last entry is `in-progress`, `elapsed_seconds` includes the time up to now. A test with the entry set 120 seconds in the past reports at least 120.
5. `task budget demo --tokens 200000` keeps `minutes` and sets `tokens`. It rewrites the existing line to `- Budget: 90 minutes, 200000 tokens`, so the brief still has exactly one `- Budget:` line, and prints the commit reminder. `task budget demo --time unlimited --tokens unlimited` gives `{"minutes": null, "tokens": null}` and `- Budget: unlimited`.
6. If the coordinator has rewritten the brief and it has no `- Budget:` line, `task budget` inserts one as the first line of `## Goal and scope`. Text elsewhere in the brief is unchanged byte for byte, including a `- Budget:` line under another heading.
7. Each of these exits 2 with a message and changes neither `task.json` nor `BRIEF.md`:
   - `--time 0`, `--tokens -5` or `--time abc` (on `task new` or `task budget`)
   - `task budget` with neither flag
   - `task budget` from a branch that isn't the task's
   - `task budget` when `BRIEF.md` has no `## Goal and scope` heading
8. Budgets never block. A task with a 1-minute budget and `"over_time": true` still moves through `in-review`, `in-uat`, `ready` and `in-pr` under the existing gates, and `verify --task` behaves as before. Editing the brief's budget line doesn't make evidence stale, because the fingerprint already excludes the task's own `.md` documents.
9. A `task.json` written by engine 0.9.0, with no `history` and no `budget`:
   - passes `task list` and `task show`; `task show` reports `"elapsed_seconds": null` and `"budget": {"minutes": null, "tokens": null}`
   - after one transition, gets `history` with exactly that transition's entry

   A record with a malformed `history` or `budget` (wrong types, an unknown status, an unparseable time, a non-positive budget) is reported as `Invalid task record for <id>`.
10. The `docs/UAT.md` scenario "Budget a task and watch its active time" passes in a throwaway project.
11. Existing tests pass on Python 3.10 and on the current 3.x. `version check` reports `0.9.0 -> 0.10.0 (minor)`.

## Risk and approvals

None.

## Design and rollout

- **`task.json` is the source of truth; the brief line is a public mirror.** Why: the engine reads only local state, and approvals already show that a committed, fixed-format brief line is visible in the PR. Cost: someone who edits the line by hand changes nothing; `task budget` overwrites it next time. Rejected: having the engine parse the budget from `BRIEF.md`. It would tie engine behaviour to prose that the coordinator rewrites.
- **The budget line goes in `## Goal and scope`, which `task budget` finds and replaces.** The `harness:start` skill rewrites the whole brief after `task new`, so the line can disappear; `task budget` restores it. Rejected: a separate `## Budget` section, which adds a heading to every brief; putting the line under `## Risk and approvals`, which would mix it with the approval gate's format.
- **Elapsed time counts only `in-progress`, `in-review` and `in-uat`.** Why: `planned`, `ready` and `in-pr` are mostly waiting on people or CI. Rejected: wall-clock time since `task new`.
- **Older records start their history at their next transition, and report `elapsed_seconds: null` until then.** Why: there is no honest start time for them. Cost: their elapsed time is undercounted. Rejected: backfilling from file times, which are unreliable across worktrees and upgrades.
- **`over_time` appears only when a time budget is set**, so consumers can tell "no budget" apart from "within budget".
- **`unlimited` is the only keyword for clearing a value.** Rejected: aliases such as `none` and `clear`, which add surface without adding meaning.
- **The engine never blocks on budgets**, so no new gate and no ADR are needed. If enforcement is wanted later, it becomes an ADR.
- **Compatibility:** an older engine ignores the new keys, so it reads 0.10.0 records without trouble; it just doesn't add history entries. The fingerprint excludes the task's own `.md` documents, and the approval and version gates skip `.harness/tasks/`. An uncommitted budget edit has to be committed before `in-uat`, `ready` or `in-pr`, the same as an approval.
- **Interface for the follow-up:** the skills/watchdog PR reads `budget` and `elapsed_seconds` from `task show` and passes the budget flags. This PR only adds fields; it renames none.
- **Rollout:** minor bump to 0.10.0 for the engine and `plugin.json`. Adopters get it through `upgrade`, with no migration step. A human acceptance check runs the new `docs/UAT.md` scenario.
