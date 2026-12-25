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
3. **Run real checks, then hand off.**
   Record the checks and relevant results, not a diary.
   The reviewer gets the brief and the actual diff in a fresh context.
   A green test suite cannot tell the reviewer whether the accepted behavior was tested in the first place.
4. **Close the loop.**
   Move back to `in-progress` if the reviewer asks for a fix.
   Rerun verification for the final diff, then commit.
5. **Accept it as a user.**
   Move to `in-uat`.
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

1. Select `harness:planner` with `/agent` and describe the feature.
   Settle any open decisions it raises, then switch back to the default agent.
2. Run `/harness:start <id> --track feature` (or `small`).
   The coordinator offers a time budget (`1h`, `2h`, `3h`, a number of minutes, `unlimited`, or an estimate it works out from the brief's criteria and past handoffs, showing its basis), creates the worktree, writes and commits the approved brief, asks you to agree to each high-risk category the brief flags (such as `auth` or `migrations`) and records your answer with `task approve`, and moves the task to `in-progress`.
   Paste the `/cwd <path>` line it gives you.
3. Run `/harness` to implement, verify, review, and accept.
   It delegates to the implementer, reviewer, and acceptance role and stops for your decisions.
   While the implementer works in the background, the coordinator checks in on a schedule: it warns you at 80% of a budget, and at 100% asks whether to extend the budget, let the agent finish, or stop it.
   It also reports a suspected stall and asks what to do.
   Nothing is stopped without your yes.
   Before `ready` it records time and approximate token usage in the handoff, which later estimates use.
4. A clean review and acceptance end with a local commit on the task branch and the task at `ready`; nothing is pushed until you ask for a PR.
   Steer it in plain words: "ready for review", "run acceptance", "send it back", "accept it", "open a PR", "address the feedback", or "merge it".
   The `harness:task` and `harness:pr` skills map these to status changes and run any missing verification or review first.

To run a command yourself without leaving Copilot, start the prompt with `!`, e.g. `!python3 .harness/harness.py task list`.

### Try the same loop by hand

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
# Implement and test in this checkout, then:
python3 .harness/harness.py verify --task
python3 .harness/harness.py task status in-review
# Give the diff and brief to a fresh reviewer, then record the result in HANDOFF.md.
git commit -am "Handle blank names"   # add any new files first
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
