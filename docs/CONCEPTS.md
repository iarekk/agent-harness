# Learn the loop with one task

An **agent** reads, proposes, or edits.
A **harness** gives it a place to work, a description of success, and a way to find out when it is wrong.
Three roles do not require three simultaneous sessions.
Start with one task handed from planner to implementer to reviewer.
Parallelize only when several tasks could also be done independently by people.

1. **Agree on behavior first.**
   For example: “Trim whitespace from a name before formatting the greeting; a blank name should say `Hello, stranger!`.”
   Keep the testable examples in `BRIEF.md`, which is committed on the task branch when the task starts.
   Briefs and handoffs are public, so leave out secrets, local paths, and private data.
   An elided implementation detail is fine; an ambiguous success condition is not.
2. **Work on an isolated checkout.**
   Ask the coordinator to create a `greeting` task; it gets its own branch (for example `<your-login>/greeting`) and worktree.
   Hand the implementer the worktree path.
   The implementer should not need your chat history.
   If the task requires a lasting design or rollout decision, use the `feature` track; otherwise `small` is enough.
3. **Run focused checks, then hand off.**
   The implementer records exact check commands, outcomes, and skips in `HANDOFF.md`, without running the full suite or writing task evidence by default.
   The coordinator then verifies the task with the configured checks and moves it to `in-review` on a pass.
   The reviewer gets the brief and the actual diff in a fresh context.
   A green test suite cannot tell the reviewer whether the accepted behavior was tested in the first place.
4. **Close the loop.**
   Move back to `in-progress` if the reviewer asks for a fix.
   Verify changed inputs before reviewing the new diff, then commit after a clean review.
   When resuming, try the actual status gate for the next stage before rerunning the suite; `task show` and the handoff don't establish freshness.
   Committing unchanged inputs or editing only the task's own documents doesn't invalidate a pass.
5. **Accept it as a user.**
   Match the review's recorded engine and fingerprint to the current passing evidence before moving to `in-uat`.
   If the binding or freshness cannot be established, go back through review; a new pass on changed inputs doesn't renew a review.
   A separate acceptance role, or you, runs the scenarios in the project's `docs/UAT.md` against the brief's criteria on the committed snapshot, without changing code.
   Record what was checked, by whom, and the outcome in `HANDOFF.md` and with `task uat`; a project with no scenarios yet records a skip with a reason.
   A pass or skip lets the task become `ready`; a failure sends it back to `in-progress`.
6. **Publish and finish.**
   Open a pull request when you ask for one (`in-pr`).
   Bot and human feedback sends it back through fixes and checks.
   On your request it's squash-merged and the task becomes `merged`.

### Drive the loop from one Copilot window

Start `copilot` in the project's primary checkout.
The default agent is the coordinator: it runs the harness commands, and you make the decisions.

1. Send `/harness <describe the feature>`.
   The coordinator plans it with the planner; settle any open decisions it raises, then approve the brief.
2. The coordinator asks for the track, `feature` or `small`, or "not yet" to stop with the approved brief and create nothing.
   For a single brief, the [plan-only close](WORKFLOW.md#plan-only) offers a proposed placeholder ID and copyable continuation command, not an existing task reference.
   It offers a time budget (`1h`, `2h`, `3h`, a number of minutes, `unlimited`, or an estimate it works out from the brief's criteria and past handoffs, showing its basis), creates the worktree, writes and commits the approved brief, asks you to agree to each high-risk category the brief flags (such as `auth` or `migrations`) and records your answer with `task approve`, and moves the task to `in-progress`.
   Paste the `/cwd <path>` line it gives you.
3. Send `/harness` to continue: implement, verify, review, and accept.
   It delegates to the implementer, reviewer, and acceptance role and stops for your decisions.
   The coordinator owns the full task run; selecting the implementer directly gets you the same focused handoff unless you explicitly ask it to verify.
   While the implementer works in the background, the coordinator checks in on a schedule: it warns you at 80% of a budget, and at 100% asks whether to extend the budget, let the agent finish, or stop it.
   It also reports a suspected stall and asks what to do.
   Nothing is stopped without your yes.
   Before `ready` it records time and approximate token usage in the handoff, which later estimates use.
4. A clean review and acceptance end with a local commit on the task branch and the task at `ready`; nothing is pushed until you ask for a PR.
   Steer it in plain words; [the reference](REFERENCE.md#steering-phrases) lists the phrases.
   The `harness:task` and `harness:pr` skills map them to status changes and run any missing verification or review first.

To select the planner and open the task yourself, see [Drive each step yourself](WORKFLOW.md#drive-each-step-yourself).

To run a command yourself without leaving Copilot, start the prompt with `!`, e.g. `!python3 .harness/harness.py task list`.

### Try the same loop by hand

Follow the [verification policy](../skills/verify/SKILL.md) when running the full checks yourself.

From a project root with the initial harness files committed:

```sh
tree=$(python3 .harness/harness.py worktree new greeting)
cd "$tree"
documents=$(python3 .harness/harness.py task new greeting --title "Handle blank names")
# Optionally add an advisory budget, e.g. --time-budget 90; task show then reports elapsed_seconds and over_time.
# Fill in "$documents/BRIEF.md", then commit the brief and handoff stub.
git add "$documents" && git commit -m "Brief: handle blank names"
# Only if the brief flags a high-risk category and you agree to it:
# python3 .harness/harness.py task approve migrations --by "<your name>" --note "<your words>"
# git commit -m "Approve migrations" "$documents/BRIEF.md"
python3 .harness/harness.py task status in-progress
# Implement, run focused checks, and record their commands, results, and skips in HANDOFF.md.
# Follow skills/verify/SKILL.md as the manual task driver: check the local attempt log
# before advancing, and use the same launch note, retained output and retry policy
# if `verify --task` is needed. Enter review only with a confirmed, current pass:
python3 .harness/harness.py task status in-review
# Capture the passing evidence's engine and fingerprint when preparing the diff for a fresh reviewer.
# Record the pair with the disposition in HANDOFF.md; only continue when it still matches passing evidence.
git commit -am "Handle blank names"   # add any new files first
# Recheck the binding after committing; if it doesn't match or the evidence gate refuses, reopen through review.
python3 .harness/harness.py task status in-uat
# Run the scenarios in docs/UAT.md as a user, note the result under "## User acceptance" in HANDOFF.md, then:
python3 .harness/harness.py task uat passed   # or: failed --reason "...", skipped --reason "..."
git commit -am "Record acceptance"
python3 .harness/harness.py task status ready
git push -u origin HEAD && gh pr create --fill
python3 .harness/harness.py task status in-pr
# After a squash merge:
python3 .harness/harness.py task status merged
```

Inside a task worktree, commands default to the task for the current branch.

Use `/agent` in Copilot CLI to select a role if you want to drive each handoff yourself.
For a prompt run, pass the namespaced role, e.g. `--agent harness:reviewer`.
Review in a fresh session in the task worktree and supply the diff.
From the primary checkout, `worktree remove greeting` removes a clean task checkout.
Once the task is merged or abandoned it also deletes the local branch and the task's local state; `worktree clean` does that for every finished task.
The committed brief and handoff stay in Git.
Don't remove a worktree with local data you still need.

When verification refuses a transition, treat it as information: the checks didn't pass on the current inputs.
When the same obstacle occurs twice, write a local `feedback new` note and decide whether the right fix is a project check, better docs, or a shared harness improvement.
