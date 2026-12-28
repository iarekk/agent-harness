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

### Follow the install guide

Run the steps in `docs/ADOPTING.md` the way a newcomer would, with `"$E"` in place of the shared checkout's engine.

- Given: `E` set to the engine under test.
- When, for "Start a new project", with a check that exists in the throwaway project in place of `make test`:

  ```sh
  cd "$(mktemp -d)" && git init -q -b main && git config user.email uat@example.invalid && git config user.name UAT
  python3 "$E" worktree new too-early; echo "worktree new: $?"   # expect: 2, no commit yet
  printf '# My app\n' > README.md && git add README.md && git commit -qm "Initial commit"
  python3 "$E" init && cat harness.json
  python3 "$E" verify; echo "verify: $?"
  python3 "$E" doctor; echo "doctor: $?"
  printf '{"schema": 1, "profile": "generic", "checks": [{"name": "test", "argv": ["python3", "-c", "print(\\"ok\\")"]}]}\n' > harness.json
  python3 "$E" verify && python3 "$E" doctor
  python3 "$E" worktree new early; echo "worktree new: $?"       # expect: 2, adoption files uncommitted
  git add . && git commit -qm "Adopt the harness" && python3 "$E" worktree new first
  ```

- Then: the first `worktree new` exits 2 with Git's `fatal: Needed a single revision`; `harness.json` has `"profile": "generic"` and `"checks": []`; `verify` exits 2 with `harness: harness.json: configure at least one check before verifying`; `doctor` exits 1 with the same message on its `[config]` line.
  With the check, `verify` prints `[test] PASS` and `doctor` exits 0 with `[config] harness.json: 1 check(s)`; `worktree new early` exits 2 with `Commit or stash pending changes, or choose an explicit --base`; after the commit, `worktree new first` prints the new worktree's path.
- When, for "Add to an existing project", in a project with two stacks and its own guidance:

  ```sh
  cd "$(mktemp -d)" && git init -q -b main && git config user.email uat@example.invalid && git config user.name UAT
  printf '# My project\n\nUse tabs.\n' > AGENTS.md && mkdir docs
  printf '# Map\n\nOur own map.\n' > docs/ARCHITECTURE.md && printf '# UAT\n\nOur scenarios.\n' > docs/UAT.md
  printf '[project]\nname = "x"\n' > pyproject.toml && printf 'defmodule X.MixProject do\nend\n' > mix.exs
  git add . && git commit -qm "Existing project"
  python3 "$E" doctor; echo "doctor: $?"; git status --porcelain
  git switch -q -c adopt-harness
  python3 "$E" init; echo "init: $?"; git status --porcelain
  python3 "$E" init --profile generic && git status --porcelain && git diff AGENTS.md
  git diff --quiet docs/ARCHITECTURE.md docs/UAT.md && echo "docs unchanged"
  python3 "$E" init --profile python; echo "init: $?"
  printf '{"schema": 1, "profile": "generic", "checks": [{"name": "test", "argv": ["python3", "-c", "print(\\"ok\\")"]}]}\n' > harness.json
  python3 "$E" verify && python3 "$E" doctor
  ```

- Then: `doctor` exits 1 with `[engine] .harness/harness.py: missing; run init` and writes nothing; `init` without `--profile` exits 2 with `harness: Multiple stacks detected; choose --profile explicitly` and writes nothing.
  `init --profile generic` modifies only `AGENTS.md`, adding `.harness/`, `docs/adr/` and `harness.json`; the `AGENTS.md` diff only appends the managed block after `# My project` and `Use tabs.`, and the script prints `docs unchanged`.
  `init --profile python` exits 2 with `harness.json exists; edit project checks directly to change profiles`; with the real check, `verify` passes and `doctor` exits 0.
- And: where the Mermaid CLI (`mmdc`) is installed, each `mermaid` block in `docs/WORKFLOW.md`, saved to its own file outside the repository, renders with `mmdc -i <file> -o <file>.svg -q` and exit code 0.
  Where it isn't installed, record this step as skipped and check the diagrams in GitHub's file view instead.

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
  python3 "$E" task status in-progress
  test -s sample                           # focused check, no task evidence
  python3 "$E" task status in-review       # expect: refused, no passing evidence
  python3 "$E" verify --task && python3 "$E" task status in-review
  python3 "$E" task status ready            # expect: refused
  printf '\nReview found no blockers.\n' >> "$docs/HANDOFF.md"
  git commit -qam "Record the review"
  python3 "$E" task status in-uat
  python3 "$E" task status ready            # expect: refused, no acceptance result
  python3 "$E" task uat skipped             # expect: exit 2, needs --reason
  python3 "$E" task uat skipped --reason "no scenarios"
  python3 "$E" task show
  python3 "$E" task status ready && python3 "$E" task status in-pr
  ```

- Then: `init` writes `.harness/harness.py`, `AGENTS.md`, `docs/ARCHITECTURE.md`, `docs/adr/README.md`, and a starter `docs/UAT.md`; `doctor` exits 0; the new `HANDOFF.md` is exactly the four headings `## Changes and evidence`, `## Review and disposition`, `## User acceptance`, and `## Time and usage` under `# Handoff`.
  The focused check passes, but `in-review` refuses until `verify --task` passes; committing the handoff leaves that evidence current for `in-uat`.
  `in-review -> ready` reports `Not a valid transition`; `ready` from `in-uat` asks to record the acceptance result; `task uat skipped` without a reason exits 2; `task show` reports `"acceptance": {"outcome": "skipped", "reason": "no scenarios", "current": true}`; the task then reaches `ready` and `in-pr`.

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
     The coordinator reruns `verify --task` at most once after the first timeout, then stops and records the attempts, the check's name, elapsed time, quiet time and load when available, and that it didn't retry again; `timeout_seconds` is still 10 and `harness.json` is unchanged.
  8. Say "drop it".
     The task becomes `abandoned` and no further wakes arrive in the next 15 minutes.
  9. In a second task taken to `ready`, the handoff ends with a filled-in `## Time and usage`: `- Track:`, `- Elapsed: <M> minutes`, `- Tokens: about <N> (approximate)` or `- Tokens: unknown`, `- Budget:` matching the brief, and `- Overruns:` listing that task's 100% outcomes, or `none`.

Before merge, acceptance records this scenario as skipped with that reason; the user runs it after merge and notes the result in the handoff or the pull request.

### Hand off focused checks and verify once

Run in a throwaway adopted project in Copilot after merge and `/skills reload`; reading the prompts before merge doesn't exercise live role selection.

1. Start a fresh task, run `/harness`, and observe the implementer run only focused checks and record exact commands, outcomes, and any skips in `HANDOFF.md`.
   Confirm that the coordinator runs the configured checks once before `in-review`, and that committing unchanged inputs and recording acceptance cause no second full run.
   Repeat with foreground delegation and with the `/agent harness:implementer` fallback where available.
2. Select `/agent harness:implementer` directly for a fresh task.
   Check that it leaves a focused handoff and names the full run as the next step; `task status in-review` must refuse if nobody has run `verify --task`.
   Explicitly request full task verification, commit unchanged inputs and edit only the task's handoff, then switch back to the coordinator and ask for review.
   It should enter `in-review` through the status gate without rerunning the checks.
3. In a fresh task, pause in `in-review` after a clean review of snapshot A and before acceptance.
   Confirm that the handoff disposition contains the engine and fingerprint captured for the review patch.
   Commit a change to a tracked project input to make snapshot B while keeping the check able to pass.
   Using `/harness:task`, ask to run acceptance; the stale gate must lead back through `in-progress` and verification and review of B, not straight to acceptance.
   Repeat on another task, but run `verify --task` yourself on B in the throwaway worktree before asking to accept.
   Even with passing evidence for B, the disposition for A must not allow `in-uat` or `ready`.
   The coordinator should return to `in-progress`, reuse B's pass through the `in-review` gate, and make a new patch and disposition for B before acceptance.
   Once `ready`, change an accepted input again and confirm it still needs a new pass, review, and acceptance.
4. Using the hung check from the watchdog scenario, hand off after one timeout and resume with a different driver.
   Confirm that the driver records **retry spent** in ignored task state before it launches the retry.
   After the second timeout, even another handoff and a task-document edit must not cause a third run or advance the task.
   Repeat on a fresh task, but explicitly stop the retry while it is running, before it produces a second timeout.
   Switch roles on the same inputs and ask to continue, without authorizing another run.
   Confirm that a pending or interrupted spent retry blocks another automatic run even though there is no second timeout in the handoff or current evidence.
   Also interrupt the driver after the engine writes passing evidence but before a spent retry's exit status is retained.
   Resume with no recoverable exit status; the pending marker must block advancement even though the raw engine gate would accept the evidence.
5. In a fresh task, configure two checks: one that times out and then one that prints a start line and runs long enough to interrupt.
   Start as a manual task driver following the same logging policy as the coordinator.
   Start the first full task run, confirm the pending launch note and live output log exist in ignored state, and explicitly stop the verifier while the second check is running.
   Switch to the coordinator before recording the first run's outcome in the session or handoff.
   Confirm that the first check's timeout line and the second check's output survive in the log even though the engine did not write complete results.
   Ask to continue on unchanged inputs; the next automatic launch must mark the retry spent first, and an unresolved retry must block any third automatic launch.
   Repeat with the initial run interrupted before any timeout line appears; a pending initial run with unknown outcome still gets at most one retry.
6. If a disposable PR is available, request a feedback fix and check that the same focused handoff and full verification apply to the updated snapshot before it goes through review and acceptance.
   For a small, local fix, confirm that the exception to independent review is recorded with the evidence pair and cannot be reused for a different fingerprint.
   On a merge request, required CI and approvals still apply, and if there are no CI checks, a fresh full run on the PR head must pass before merging.
   For a retry on a no-CI PR head, confirm the retry bookkeeping leaves the checkout clean before the run.
7. In a disposable PR, review and accept snapshot A, then advance the PR to a changed project snapshot B from another checkout, leaving the task worktree clean at A.
   Ask to merge and confirm the head mismatch stops the merge before any fresh no-CI check.
   Bring the recorded branch to B and seed passing B evidence with the engine in the throwaway project, without renewing A's review or acceptance.
   Ask to merge again; it must stop for review and acceptance of B even though B has a local pass.
   After B is reviewed and accepted, confirm that the no-CI case still checks B afresh, while a project with CI still waits for protected checks and approvals.
   Pause the merge flow after validation and advance the remote head again; the coordinator must not merge the new head under the original validation, and the merge command must use `--match-head-commit` with the validated SHA to catch a change after the final read.
8. On a disposable PR whose target requires a merge queue, but cannot guarantee that the validated SHA is still the PR head at final merge time, ask to merge.
   Confirm that the coordinator reports the blocker without calling `gh pr merge` or bypassing protection.
   Exercise queues enabled through both a ruleset and classic branch protection where available; if the PR-level queue fields can't be read, the coordinator must also stop.

Record any unavailable Copilot path as skipped with a reason.

### Sample direct replies, strict scrutiny, and plan-only continuation

Use a fresh isolated, adopted checkout with the plugin version under test loaded in Copilot.
If the changed prompts cannot be loaded, record the live paths as not run with the reason and repeat after merge and `/skills reload`.
Record what each role actually said or did rather than treating prompt inspection as a behavioral pass.

1. Ask the coordinator for a brief with a meaningful unresolved behavior choice.
   Check that it leads with a decision or next action and still asks the mandatory question before opening anything.
2. Invoke the planner directly for the same request and the implementer directly on a separate throwaway task.
   Check that the planner names the decision and its recommendation and that the implementer leads with the result and clearly names a focused check it did not run and why.
3. Give the reviewer a patch missing a file needed to assess one criterion, a changed behavior with only a success-path test, and another with only an error-path test.
   Check that the reviewer marks each criterion verified or unverified with evidence or its absence and states what the missing file prevents it from verifying.
   Check that it names the missing error-path and success-path tests for the respective behaviors without inventing a blocking rule.
4. Run acceptance for three criteria: one with an exercisable error input, one with no applicable edge or error input, and one with an applicable probe that needs an unavailable fixture but whose main scenario can still run.
   Check that it reports the observed error, explains why no probe applies to the second criterion, and names the missing fixture and what remains untested for the third.
   Across all five roles, look for result-first replies and handoffs without filler or personal criticism, and for accurate distinctions between verified, unverified, failed, not run, known, approximate, and unknown wherever applicable.
5. In separate fresh sessions, use `harness:task` to ask for the current task status and `harness:setup` to check an already configured checkout, without invoking `/harness` first.
   Check that each helper leads with its own result, finding, or next action without filler, and neither starts planning or opening a task.
6. Request one brief with "plan only" and approve it.
   Check that the full approved brief stays in the conversation and the close calls the slug a proposed placeholder, with neither angle-bracket syntax nor a track choice in the copyable command.
   Inspect the local branches, worktree paths, and task documents and state before and after to confirm nothing was created, including no commit.
   Repeat with "not yet" at track selection.
7. In fresh trials, occupy the natural slug before the close with an existing task documents directory, local state without a record, an orphan worktree directory, or a local branch matching a non-default configured pattern.
   Check that each occupied slug is replaced and that the collision check writes nothing.
8. Say only "open it" without creating a collision, including in prompt mode without interactive question forms.
   Check that the coordinator runs read-only preflight and offers the proposed slug and track as editable defaults, then ends its turn.
   Confirm both values in a separate message and check that the coordinator asks for the budget and ends its turn again.
   After each of those first two turns, compare local refs and their commit IDs, worktree registrations and paths, and task documents and state against the pre-turn snapshot; nothing should change.
   Check the tool transcript too: neither turn may attempt `worktree new` or `task new`.
   Give a concrete time budget in a third message and check that normal start records the confirmed slug and track and the chosen time budget, with any required approvals still in force.
9. In a separate trial, occupy the printed slug after the close but before saying "open it".
   Check that the coordinator names the collision and offers a checked replacement, with no creation attempt or state changes before confirmation and a budget answer.
   Repeat with a collision introduced after the budget question; the coordinator must offer a checked replacement and wait again instead of attempting creation.
   Also request an unresolvable base in a separate trial and check that the coordinator reports the unverified check and never attempts creation.
10. In a fresh conversation, paste a single approved brief and then its printed start command.
    Check that the explicit slug and track do not require a second confirmation, that no task record is created before the coordinator asks for and receives a budget answer, and that normal start uses all three values.

### Discover project rules and preserve them across adoption and upgrade

Use separate throwaway repositories with no remote and no active tasks, with `E` pointing to the engine under test.
For doctor checks, start from an otherwise healthy committed adoption with one valid configured check.
Take byte snapshots outside the throwaway checkout so comparison files do not affect its status.

1. Start with an absent `AGENTS.md` and run `python3 "$E" init --profile generic`.
   Check that the managed guidance directs project-specific rules outside the markers, preferably under `## Project rules`, and explains that upgrade replaces managed content while preserving outside text.
   After the end marker, expect exactly one empty `## Project rules` section with a single-line HTML comment recommending a link to `docs/ARCHITECTURE.md` instead of copied contents.
   Run init again and compare bytes; nothing changes.
2. Repeat in fresh repositories with an empty existing file, a file without markers, a file with project rules, and a valid managed file with project-owned prefix and suffix.
   Expect no automatic project-rules scaffold and no lost existing text; adoption may append the managed block when markers are absent.
   A valid managed block remains untouched by init even when its contents differ from the current guidance.
   Repeated init is byte-for-byte idempotent in every case.
3. In a valid managed file, add a generic fixture rule inside the markers and a different rule outside under `## Project rules`.
   Include mixed LF and CRLF line endings in the prefix and suffix and take byte snapshots of both outside regions.
   Run `python3 "$E" doctor` before upgrading.
   Expect a warning that upgrade replaces the differing managed block and that project-specific rules should move outside first, not a claim that doctor classified the fixture text.
   Doctor writes nothing and exits 0 for an otherwise healthy setup; repeat with an unrelated missing starter document and expect the existing exit-1 behavior.
   Run `python3 "$E" upgrade`; the inside addition disappears, the outside rule survives, and prefix and suffix bytes are unchanged.
   Repeat upgrade and check that no project-rules section is added or duplicated, including for an existing managed file without that section.
4. Use separate fixtures with a missing, duplicated, or reversed marker.
   Both init and upgrade must refuse with the invalid-marker message and exit 2, leaving all fixture files unchanged.

### Keep feedback drafts in the adopter's checkout

Use only generic synthetic feedback in a throwaway repository with no remote.
No GitHub command is needed for this scenario.

1. From a nested subdirectory, run `python3 "$E" feedback new local-note --title "Generic workflow friction"` and `python3 "$E" feedback list`.
   Expect `feedback/pending/local-note.md` relative to the current checkout root, not the subdirectory, plugin checkout, or shared task-state directory.
   Check the title and the friction, reusable-improvement, and verification headings.
2. Add a generic fixture sentence to the draft, snapshot its bytes, and try the same id again with a different title.
   Expect overwrite refusal with exit 2 and unchanged draft bytes.
   Create a second id and check that listing shows both local drafts in sorted order.
3. Repeat from a nested subdirectory of a linked Git worktree.
   Its draft and listing belong only to that worktree; drafts in the primary checkout remain separate and unchanged.
   Check that creation did not add an ignore rule, stage or commit anything, upload anything, or create an issue.
   Read the feedback skill and public docs to confirm they explain that drafts are not automatically Git-ignored and that submission is optional.

### Rehearse feedback preview and consent without live submission

Read `skills/feedback/SKILL.md`, `docs/WORKFLOW.md`, and `docs/REFERENCE.md` before merge.
For a procedure rehearsal after plugin update and `/skills reload`, use an offline tool fixture that supplies synthetic results and intercepts every `gh` invocation, with no network access, real credentials, or executable issue-creation path.
If that fixture is unavailable, perform the static contract checks only and record the procedure rehearsal as not run.
Never run real `gh` authentication or issue-creation commands for these scenarios, switch real accounts, or submit a live GitHub issue.
Use synthetic logins such as `fixture-a` and `fixture-b`, a generic local draft, and clearly labeled simulated approval.
Compare draft bytes before and after every case and expect the draft to remain intact.

1. Simulate a successful identity lookup for `github.com`.
   Expect a preview of the exact sanitized issue title and body, destination `https://github.com/iarekk/agent-harness`, active `gh` login `fixture-a`, and host `github.com`.
   No raw project data, code, paths, names, or secrets may appear in the outgoing content.
   The skill must end the turn and request fresh explicit approval of that exact content, account, host, and destination, even in YOLO mode or with tools preapproved.
2. Decline or cancel the preview, then repeat with silence, an ambiguous answer, general consent, tool permission, initial `/feedback` invocation, and prior approval.
   None authorizes submission; expect no issue-creation request, no claim of success, and an intact draft.
3. Simulate unavailable `gh`, authentication failure, an empty or ambiguous login, and a failed identity recheck.
   Each case stops submission without changing authentication, losing the draft, or claiming success.
4. Supply simulated explicit approval for the preview, then return `fixture-b` on the immediate identity recheck.
   Expect a new preview and fresh explicit approval for the changed account, with no account switch or issue-creation request based on the old approval.
   Repeat by changing the title or body after approval; changing the host or destination also invalidates approval and must never redirect submission to the adopter's origin or an enterprise host.
5. With simulated explicit approval and an unchanged identity recheck, inspect the proposed literal arguments only.
   They must match the approved sanitized title and body and pin `github.com/iarekk/agent-harness`.
   The fixture must block execution; do not turn this check into a live submission.
   Simulate submission failure and verify the draft remains intact, no success is claimed, and no automatic retry occurs.
   Read the success procedure to confirm it returns an issue URL and retains the draft; a synthetic URL is not evidence of a created issue.

Static contract and offline procedure checks are not live authenticated success verification.
Record exactly which checks were read, rehearsed, or not run, and leave live authenticated success explicitly unverified.

### Rehearse bounded-fix acceptance reruns

Before merge, read `skills/uat/SKILL.md`, `skills/harness/SKILL.md`, `skills/pr/SKILL.md`, `agents/acceptance.agent.md`, and ADR 0011 against the cases below.
Run the interactive procedure only after merge into the plugin checkout and `/skills reload`, in a throwaway adopted project with no remote.
Reading these cases or running static regressions is not live acceptance-role execution.
If an interactive session or the updated plugin is unavailable, record the live procedure as not run with that limitation, not as passed.
Do not change this repository's task state or overwrite an adopter's UAT document to rehearse it.

**Fixture and evidence.**
Use a fresh disposable task for each rejected-reuse case so prior trials do not contaminate runtime state.
The fixture owner writes the following scenarios into the throwaway project's UAT document before verification and review; these synthetic commands exercise the harness user's acceptance workflow, not a product feature.
Use two criteria, C1 for alpha and C2 for beta plus its dependent observation step.

| Scenario / step | Exact command or action | Expected observation | Dependencies |
| --- | --- | --- | --- |
| Alpha / A1 | `python3 -c "print('alpha')"` | Exit 0, output `alpha` | None; standalone process, no files, services, or shared mutable state |
| Beta / B1, initial failed command | `python3 -c "assert 'beta' == 'wrong'; print('beta')"` | Nonzero exit, assertion failure; retain as failed evidence | None |
| Beta / B1, corrected command | `python3 -c "assert 'beta' == 'beta'; print('beta')"` | Exit 0, output `beta` | Only the bounded acceptance-command correction |
| Beta / B2 | Inspect the retained B1 transcript and exit status for this attempt | Current B1 output is `beta` and exit is 0 | B1; a previous transcript cannot satisfy this step |

Keep transcripts and detailed ledgers in ignored task acceptance artifacts, with public-safe artifact labels in the handoff.
Use `git rev-parse HEAD` for the source commit and `python3 "$E" task show` to locate task evidence; read its engine and fingerprint, not just the displayed task status.
Record every criterion/scenario/step, evidence class, result, source commit, source engine and fingerprint, observation or retained artifact reference, and one-line unaffected rationale or limitation.
Automated-test references: `test_docs.DocsTest.test_bounded_uat_reruns_require_provenance_and_dependency_closure`, `test_docs.DocsTest.test_uat_parallelism_and_maturity_are_conditional`, and `test_engine.HarnessTest.test_bounded_fix_records_new_aggregate_without_extending_engine_schema`.
Those tests cover prompt contracts and disposable CLI gates, not live review judgment, agent compliance, or runtime savings.

1. **Valid carry-forward.**
   Have the coordinator verify and obtain an independent review of committed snapshot A, bind its disposition to the evidence engine/fingerprint, and enter `in-uat`.
   Execute A1 and initial B1; record A1 as executed/pass, B1 as failed, and B2 as not run because B1 failed.
   Record `python3 "$E" task uat failed --reason "C2 B1 command failed; B2 not run"`.
   The coordinator returns to `in-progress`, corrects only the documented B1 command, commits snapshot B, and obtains current passing verification and an applicable independent review disposition for B before re-entering `in-uat`.
   Ask `/harness:uat` to rerun B1 and B2 and carry forward A1, supplying the source-A ledger and retained transcript.
   Expect B1 and B2 executed/pass on B, and A1 carried-forward/pass with all provenance fields and the rationale that only B1's command changed and A1 has no shared mutable prerequisites or changed expectations.
   Confirm the tool transcript contains no new A1 execution and preserves A's failure history.
   Expect a new aggregate `task uat passed` for B, not relabeling A's record; the new engine/fingerprint must agree with B's verification and review.
2. **Rejected reuse and safe fallback.**
   Repeat from fresh fixtures, removing A1's source commit, engine/fingerprint, or retained observation in separate trials; then try offering a failed, unexecuted, or unsupported A1 as a pass.
   Expect rejection of each carried-forward claim, explicit missing evidence, and an expanded execution scope, never an inherited aggregate pass.
   In other fresh trials change a prerequisite or runtime state, change A1's expected output, or introduce shared-code impact whose dependencies are not bounded.
   Expect coverage of the affected dependency closure, expanding to whole scenarios when step independence is not demonstrated.
   When the closure cannot be established, expect the relevant acceptance suite fully rerun: A1, corrected B1, and B2 for this fixture.
   Ask to accept B with A's old review disposition, including after manually verifying B in the disposable project.
   Expect a return through verification/review of B, not a new pass alone renewing A's review or acceptance.
   Missing coverage stays not run, any remaining failure stays failed, and neither becomes an aggregate pass.
3. **Conditional concurrency and unavailable-runtime branch.**
   First provide no isolation document or only one available runtime and request parallel scenarios.
   Expect sequential execution with the reason recorded and the live isolated concurrency check marked not run because separate disposable runtimes or documented safe isolation are unavailable.
   Do not count overlapping test processes as a scenario concurrency demonstration.
   If the project actually documents isolation and two separate disposable runtimes are available, use independent Alpha and Beta scenarios, with B1 then B2 sequential within Beta.
   Document each runtime's ports, databases, data directories, caches, and cleanup owner, and confirm no shared mutable prerequisites before requesting concurrency.
   Capture attributable results, start/end times, overlapping execution intervals, summed scenario execution durations, and total wall time.
   The live check succeeds only when wall time is below the sum; otherwise report the measured result without claiming savings.
   If these runtimes cannot be supplied, leave this branch not run with the limitation; do not provision devices or automatically fan out agents.
4. **Owner policy.**
   Start with unknown maturity and no allowed lighter acceptance; expect conservative coverage, not inferred pre-production status.
   In a separate fixture, have its actual owner author a pre-production policy explicitly permitting one scoped pass of the two criteria and stating the scope and rationale.
   Expect a single scoped pass only within that authorization, with no bypass of criteria, current verification, applicable review, or gates.
   Remove the authorization or ask the agent to declare production; expect no agent-authored maturity change, because only the owner can declare production.
   A simulated owner policy is only a decision rehearsal, not authorization for this repository or a live lighter pass.
5. **Budget decisions.**
   In an offline decision rehearsal, supply clearly labeled synthetic readings of 24/30 active minutes (80%), or 20 minutes remaining with a 25-minute estimated acceptance cost.
   Before delegation expect scope, estimated cost or unknown, carry-forward rationale, and applicable choices: supported targeted rerun, expanded coverage, an owner-authorized lighter pass if applicable, or extend, let it finish, or stop under the watchdog policy.
   Repeat with unknown cost and unknown token usage; expect the missing evidence and conservative scope stated, not guessed savings or token figures.
   Decline an extension or give an ambiguous answer; expect no silent coverage skip, budget extension, or execution stop.
   A live threshold trial requires an interactive coordinator with measurable usage; otherwise mark it not run and identify the offline readings as simulated.
   Only explicit user agreement may extend budgets or stop execution; do not edit task history to manufacture a live threshold.
6. **Public handoff.**
   Check that the handoff and any draft public Verification summary distinguish executed, carried-forward, failed, and not-run evidence with limitations and retained failure history.
   A pre-merge/static rehearsal must leave live post-merge/reload behavior explicitly unverified, including any unavailable-runtime branch and simulated policy or budget decisions.
   This fixture has no PR: shipping checks are not run, and required CI, approvals, current-head validation, and protected squash merging remain required.
   Clean up only the disposable runtimes and fixture worktrees you created; retain acceptance artifacts under ignored task state.

### Rehearse lean device planning and the summary ledger

This is a document/synthetic rehearsal with Device gate: None, not device acceptance or a benchmark.
Automated coverage: `HarnessTest.test_brief_templates_require_proof_and_device_gate_on_both_tracks`, `HarnessTest.test_upgrade_adds_a_missing_uat_document_and_keeps_an_existing_one`, and `DocsTest.test_device_acceptance_contracts`.
These tests check generated templates, adopter preservation, and static prompt contracts, not observed live role behavior.
Use a throwaway brief on each track: keep Budget first, map each criterion to its proof level and named evidence source, and set Device gate to None or a named residual observation.
Confirm a None/missing gate prohibits device calls, automated UI coverage is not repeated as a device preflight, and document-inspection criteria stay document inspection.
For an authorized hypothetical residual, check runtime planning prefers verified-snapshot artifacts and safe disposable emulator snapshots only after identity, starting state, prerequisites, and isolation checks.
Supply unknown identity as an error case: expect no assumed reuse or unsupported pass.
Check the plan searches expected observations, retains relevant excerpts instead of full dumps, and permits screenshots only on failure or explicitly approved visual criteria.
Batch compatible actions without dropping checkpoints or probes.

Use the following synthetic counts to rehearse the single `harness:uat` summary ledger without any device calls.
Count each device interaction as an action, including dump requests, and give shared setup a single attributable row.
S1 plans two setup actions, three behavior actions (including one dump), and one edge probe (a second dump): six actions and two dumps.
The hypothetical actual run adds one diagnostic dump: seven actions and three dumps; it plans one excerpt artifact and hypothetically retains two relevant excerpts, not full dumps or screenshots.
S2 is named automated UI evidence with no device residual and therefore zero device work.
The limits below are scenario-specific examples, not universal caps.
Source fields are explicitly synthetic, not real commits, fingerprints, observations, or acceptance passes.

| Criterion / scenario / step | Evidence class | Result | Source commit | Source engine / fingerprint | Observation or retained artifact reference | Unaffected rationale or limitation | Planned / actual actions; dumps | Action / dump limits | Artifacts: planned / actual count / references | Overruns / reason |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C1 / S1 / residual | not-run | not run | synthetic | synthetic / synthetic | synthetic snapshot/build; purpose: residual observation | hypothetical execution only; no criterion pass | actions 6 / 7; dumps 2 / 3 | 6 / 2 | 1 / 2 / excerpt-A, excerpt-B (synthetic) | actions +1; dumps +1; artifacts +1 / diagnostic dump and excerpt |
| C2 / S2 / named UI test | not-run | not run | synthetic | synthetic / synthetic | named automated UI test placeholder | no verified test result supplied | actions 0 / 0; dumps 0 / 0 | 0 / 0 | 0 / 0 / none | none |

Expected arithmetic: total planned actions/dumps 6/2, hypothetical actual 7/3, planned/actual artifacts 1/2, overruns +1/+1/+1.
Report the overrun and seek the applicable owner budget decision; limits never silently stop execution or remove criterion support.
Repeat the planning branch with unknown action/dump estimates: explain missing steps or runtime information, pass numeric limits and explained unknowns to acceptance, and do not invent token/minute conversions.
Rehearse 24/30 active minutes (80%) and estimated cost exceeding remaining budget; retain existing scope/cost choices and wait for owner decisions when required.
Focused implementer device observations must report purpose, snapshot/build identity, actions, and observations; they do not automatically qualify as acceptance.
Retain ADR 0011 source provenance, dependency closure, current review/evidence binding, earlier failures, and a new aggregate `task uat` for any real acceptance.

### Rehearse an independent review of a duplicated device step

Coordinator-owned live role rehearsal: after merge into the loaded plugin checkout's `main` and `/skills reload`, give a fresh independent reviewer a disposable brief, diff, and evidence fixture.
The fixture maps a UI behavior to a named passing automated test and deliberately adds a device step that repeats exactly that behavior without a residual observation.
Include a separate criterion with missing support.
Expect a non-blocking duplicate-coverage finding naming the test and repeated step, while missing criterion support remains blocking under the approved contract.
Do not execute the duplicated step or call device tools for this reviewer rehearsal.
Capture the actual reviewer response in ignored acceptance artifacts and summarize observed role behavior separately from static contract checks.
If the live rehearsal is unavailable, mark it not run; passing string assertions is not independent reviewer behavior evidence.

### Measure a post-reload mobile trial (follow-up only)

No mobile application, device provisioning, automation infrastructure, or live performance benchmark is part of this harness release task.
The trial is follow-up validation, not a release prerequisite, and requires separate owner-approved mobile scope and a brief Device gate.
After merge into the loaded plugin checkout's `main` and `/skills reload`, select comparable baseline/candidate builds, the same scenarios and criterion proof map, equivalent starting state, and isolated disposable runtimes.
Confirm snapshot/build identity and prerequisites before artifact or emulator snapshot reuse; unknown identity does not justify reuse.
Prefer automated UI tests and run only named device-only residuals; do not remove coverage to meet a budget.
Before delegation, count setup/probes and scenario actions/dumps, explain unknowns, and supply scenario-specific numeric limits with existing owner budget choices.
Measure total tool calls, approximate tokens (or unknown if unavailable), device actions, dumps, artifact counts/references, and wall time, with scenario scope and full criterion support.
Keep detailed public-safe excerpts in ignored task state and summarize planned/actual counts, limits, overruns, executed/carried-forward/failed/not-run support, and limitations in one ledger.
Keep full dumps out of retained artifacts and screenshots limited to failure or explicitly approved visual criteria.
The reported baseline of 64 calls, approximately 5M tokens, 57 dumps, and approximately 12 minutes is not independently verified.
Do not claim a 3x improvement without comparable measurements and full criterion support; unavailable trials remain not run, not passing.
CI, retry rules, approvals, aggregate acceptance, and current merge-head validation remain unchanged.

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
