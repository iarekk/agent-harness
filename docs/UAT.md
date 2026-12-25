# User acceptance

The harness's users are people and agents who adopt it in a project and take tasks through the engine CLI.
Acceptance runs the engine under test against a throwaway project, the way an adopter would, after a clean review.

## How to run the product as a user

From the task worktree, call the engine under test directly: `python3 <worktree>/engine/harness.py <command>`.
Run it from inside the throwaway project, never from this repository, so the source-repository special cases don't apply.
Python 3.10 or newer and Git are the only requirements.
Skills and agents can't be exercised this way; they take effect only after merge and `/skills reload`, so check them by reading.

## Isolation

Create the throwaway project with `mktemp -d` outside every worktree.
It has no remote, so `doctor` reports branch protection as not checked and makes no network calls.
Delete it afterwards, together with its sibling `<project>.worktrees/` folder that `worktree new` creates.
Keep logs under the ignored `.harness/state/<id>/uat/` of this repository's primary checkout.

## Scenarios

### Adopt the harness and take a task through the lifecycle

- Given: an empty Git repository with a committed file `sample` containing `ready`, and `E` set to the engine under test.
- When:

  ```sh
  cd "$(mktemp -d)" && git init -q -b main && git config user.email uat@example.invalid && git config user.name UAT
  printf ready > sample && python3 "$E" init --profile generic
  printf '{"schema": 1, "checks": [{"name": "check", "argv": ["python3", "-c", "assert open(\\"sample\\").read() == \\"ready\\""]}]}\n' > harness.json
  git add . && git commit -qm "Adopt harness" && python3 "$E" doctor
  tree=$(python3 "$E" worktree new demo) && cd "$tree"
  docs=$(python3 "$E" task new demo --title Demo) && git add "$docs" && git commit -qm "Brief: demo"
  python3 "$E" task status in-progress && python3 "$E" verify --task && python3 "$E" task status in-review
  python3 "$E" task status ready            # expect: refused
  python3 "$E" task status in-uat
  python3 "$E" task status ready            # expect: refused, no acceptance result
  python3 "$E" task uat skipped             # expect: exit 2, needs --reason
  python3 "$E" task uat skipped --reason "no scenarios"
  python3 "$E" task show
  python3 "$E" task status ready && python3 "$E" task status in-pr
  ```

- Then: `init` writes `.harness/harness.py`, `AGENTS.md`, `docs/ARCHITECTURE.md`, `docs/adr/README.md`, and a starter `docs/UAT.md`; `doctor` exits 0; the new `HANDOFF.md` is exactly the four headings `## Changes and evidence`, `## Review and disposition`, `## User acceptance`, and `## Time and usage` under `# Handoff`; `in-review -> ready` reports `Not a valid transition`; `ready` from `in-uat` asks to record the acceptance result; `task uat skipped` without a reason exits 2; `task show` reports `"acceptance": {"outcome": "skipped", "reason": "no scenarios", "current": true}`; the task then reaches `ready` and `in-pr`.

### Watch a slow or hung check

- Given: the adopted project from the first scenario, in the `demo` task's worktree with the task back in `in-progress` (`task status in-progress`).
- When:

  ```sh
  printf '{"schema": 1, "heartbeat_seconds": 1, "checks": [{"name": "slow", "argv": ["python3", "-c", "import sys, time; sys.stdout.write(\\".\\"); sys.stdout.flush(); time.sleep(3)"]}]}\n' > harness.json
  python3 "$E" verify --task & sleep 1.5; python3 "$E" task show; wait
  printf '{"schema": 1, "checks": [{"name": "hang", "timeout_seconds": 1, "argv": ["sh", "-c", "sleep 30 & echo $! > local.pid; wait"]}]}\n' > harness.json
  python3 "$E" verify; ps -p "$(cat local.pid)"   # expect: verify exits 1, ps finds no process
  printf '{"schema": 1, "heartbeat_seconds": 0, "checks": [{"name": "c", "argv": ["true"]}]}\n' > harness.json
  python3 "$E" verify; python3 "$E" doctor      # expect: exit 2, then exit 1
  git checkout harness.json && rm -f local.pid
  ```

- Then: the `.` appears before the slow check ends; `verify` prints at least two `[slow] still running: ...s elapsed, quiet ...s, load ... on ... CPUs` lines and `[slow] PASS`; `task show` during the run reports `"progress"` with `"check": "slow"` and `"stale": false`; the hung check prints `[hang] timed out after 1s:` with elapsed time, quiet time, and load, then `[hang] FAIL (124)`, and its background `sleep` is gone; `heartbeat_seconds: 0` makes `verify` and `doctor` report `heartbeat_seconds must be a positive integer`.
  For a stale record, give the slow check a 30-second sleep, start `verify --task` in the background, force-kill the `verify` process (SIGKILL), stop the orphaned check, wait four seconds, and run `task show`: it reports `"stale": true`.

### Budget a task and watch its active time

- Given: the adopted project from the first scenario, `project` set to its primary checkout, and `E` set to the engine under test.
- When:

  ```sh
  cd "$project" && tree=$(python3 "$E" worktree new timed) && cd "$tree"
  python3 "$E" task new timed --title Timed --time-budget 0      # expect: exit 2, nothing created
  docs=$(python3 "$E" task new timed --title Timed --time-budget 1)
  grep -A2 '## Goal and scope' "$docs/BRIEF.md"
  git add "$docs" && git commit -qm "Brief: timed"
  python3 "$E" task show                                         # expect: elapsed_seconds 0, over_time false
  python3 "$E" task status in-progress && sleep 61
  python3 "$E" task show
  python3 "$E" task budget --tokens 200000 && grep -c -- '- Budget:' "$docs/BRIEF.md"
  python3 "$E" task budget                                       # expect: exit 2
  python3 "$E" task budget --time abc                            # expect: exit 2
  python3 "$E" verify --task && python3 "$E" task status in-review
  git commit -qam "Record the budget" && python3 "$E" task status in-uat
  python3 "$E" task uat skipped --reason "budget scenario" && python3 "$E" task status ready
  python3 "$E" task show
  ```

- Then: `--time-budget 0` exits 2 with `positive integer or unlimited` and creates no `.harness/state/timed/` or `.harness/tasks/timed/`; the brief shows `## Goal and scope`, a blank line, then `- Budget: 1 minutes, unlimited tokens`; the first `task show` reports `"budget": {"minutes": 1, "tokens": null}`, a one-entry `planned` history, `"elapsed_seconds": 0` and `"over_time": false`; after the sleep it reports `elapsed_seconds` of at least 61 and `"over_time": true`; `task budget --tokens 200000` prints `- Budget: 1 minutes, 200000 tokens` and the commit reminder, and the brief has exactly one `- Budget:` line; `task budget` without flags and with `--time abc` exit 2; the over-budget task still reaches `ready`, and the last `task show` lists `planned`, `in-progress`, `in-review`, `in-uat`, `ready` in `history` with nondecreasing UTC times.
  For an older record, delete `history` and `budget` from `.harness/state/timed/task.json` in the primary checkout: `task show` reports `"elapsed_seconds": null` and `"budget": {"minutes": null, "tokens": null}`, and after `task status in-progress` `history` holds only that entry.

### Prepare a review patch

- Given: the adopted project from the first scenario, `project` set to its primary checkout, and `E` set to the engine under test.
- When:

  ```sh
  cd "$project" && tree=$(python3 "$E" worktree new patched) && cd "$tree"
  docs=$(python3 "$E" task new patched --title Patched) && git add "$docs" && git commit -qm "Brief: patched"
  python3 "$E" task status in-progress
  printf 'committed\n' > committed.txt && git add committed.txt && git commit -qm "Committed change"
  printf 'staged\n' > staged.txt && git add staged.txt
  printf ' and unstaged\n' >> sample
  printf 'new\n' > new.txt && printf 'scratch\n' > stray.txt
  before=$(git status --porcelain)
  out=$(python3 "$E" review patch --include new.txt) && printf '%s\n' "$out"
  [ "$before" = "$(git status --porcelain)" ] && echo "status unchanged"
  patch=$(printf '%s\n' "$out" | head -n 1)
  python3 "$E" review patch --include missing.txt    # expect: exit 2, patch kept
  git worktree add -q --detach "$tree.replay" "$(git merge-base main HEAD)"
  git -C "$tree.replay" apply --check "$patch" && echo "applies cleanly"
  git worktree remove "$tree.replay"
  ```

- Then: the first line is the absolute path of `.harness/state/patched/review.patch` in the primary checkout; then `Base: refs/heads/main (<short commit>)`; status lines `A .harness/tasks/patched/BRIEF.md`, `A .harness/tasks/patched/HANDOFF.md`, `A committed.txt`, `A new.txt`, `M sample`, and `A staged.txt`; `Size: <bytes> bytes, <lines> lines`; and `Untracked, not included:` followed by `  stray.txt` only.
  The script prints `status unchanged`; the `--include missing.txt` run exits 2 with `Cannot include missing.txt: it does not exist` and leaves the patch as it was; the script prints `applies cleanly`.
  The patch shows `sample` with its unstaged line and has no `stray.txt`.

### Watch an agent against its budget

Run by a human in Copilot with the plugin loaded, after merge and `/skills reload`.
The watchdog, the budget offer, and the 80% and 100% prompts live in skills, which only load from the plugin's checkout, and they depend on background subagents, scheduled prompts, and the session store, which exist only in an interactive Copilot session; the acceptance role can't drive them.
Use the throwaway project from the first scenario, with its `check` replaced by a slow one (`"argv": ["python3", "-c", "import time; time.sleep(200)"]`, `"heartbeat_seconds": 5`) once the slow-check steps begin.

- Given: Copilot started in the throwaway project's primary checkout with the harness plugin loaded, and a planner-approved `small` brief with 3 acceptance criteria.
- When and then:
  1. Run `/harness:start watch --track small` and answer `estimate`.
     The coordinator offers `1h`, `2h`, `3h`, `estimate`, a number of minutes, or `unlimited`, says tokens default to `unlimited`, and shows `Estimate: 30 minutes (10 min × 3 criteria, default rate; 0 past samples)`, or the median of past samples if 3 exist.
  2. Answer `5` instead.
     `task show` reports `"budget": {"minutes": 5, "tokens": null}`, and the committed brief's first line under `## Goal and scope` is `- Budget: 5 minutes, unlimited tokens`.
  3. Run `/harness`.
     The implementer starts in the background.
     By about 4 minutes of active time the coordinator warns `Time: 4 of 5 minutes (80%)`, once.
  4. At 5 minutes it asks the agent to wrap up and offers extend, let it finish, or stop.
     Answer "give it another 10 minutes".
     The task branch gains a commit `Budget: 15 minutes, unlimited tokens` that changes only `BRIEF.md`, and the 80% warning comes again at 12 minutes.
  5. While `verify --task` runs the slow check (the 100% prompt may come again during steps 5–7 as the budget runs out; answer it as you like), the coordinator wakes about every 120 s instead of 600 s.
  6. Force-stop that `verify` process (SIGKILL) from another terminal.
     Within a wake the coordinator reports a suspected stall under rule (b), with the stale `progress` readings, and offers to wait, nudge, or stop.
     Nothing is stopped until you say so.
  7. Give the slow check `"timeout_seconds": 10`.
     The implementer reruns `verify --task` once after the first timeout, then stops and reports the check's name, elapsed time, quiet time and load, and that it didn't retry again; `timeout_seconds` is still 10, and the implementer left `harness.json` as you set it.
  8. Say "drop it".
     The task becomes `abandoned` and no further wakes arrive in the next 15 minutes.
  9. In a second task taken to `ready`, the handoff ends with a filled-in `## Time and usage`: `- Track:`, `- Elapsed: <M> minutes`, `- Tokens: about <N> (approximate)` or `- Tokens: unknown`, `- Budget:` matching the brief, and `- Overruns:` listing that task's 100% outcomes, or `none`.

Before merge, acceptance records this scenario as skipped with that reason; the user runs it after merge and notes the result in the handoff or the pull request.

### Upgrade an older adoption

- Given: a project adopted with the previous engine release (or with `docs/UAT.md` deleted and committed), and no active task.
- When: `python3 "$E" upgrade`, then `python3 "$E" doctor`.
- Then: `upgrade` prints `Added docs/UAT.md` and the managed block in `AGENTS.md` mentions `in-uat`; `doctor` exits 0.
  Running `upgrade` again leaves an edited `docs/UAT.md` unchanged.

## Evidence to capture

The terminal output of each scenario, saved as a log under `.harness/state/<id>/uat/`, and a one-line result per scenario in the task's `HANDOFF.md` under `## User acceptance`.

## Growing this document

Add a scenario when the engine gains a user-visible command or gate.
Scenarios that are stable belong in `tests/test_engine.py` too; keep them here when they show the adopter's path end to end.
