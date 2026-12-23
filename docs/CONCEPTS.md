# Learn the loop with one task

An **agent** reads, proposes, or edits. A **harness** gives it a place to work, a description of success, and a way to find out when it is wrong. Three roles do not require three simultaneous sessions. Start with one task handed from planner to implementer to reviewer. Parallelize only when several tasks could also be done independently by people.

1. **Agree on behavior first.** For example: “Trim whitespace from a name before formatting the greeting; a blank name should say `Hello, stranger!`.” Keep the testable examples in `BRIEF.md`. An elided implementation detail is fine; an ambiguous success condition is not.
2. **Work on an isolated checkout.** Ask the coordinator to create `harness/greeting` and hand the implementer the worktree path. The implementer should not need your chat history. If the task requires a lasting design or rollout decision, use the `feature` track; otherwise `small` is enough.
3. **Run real checks, then hand off.** Record the checks and relevant results, not a diary. The reviewer gets the brief and the actual diff in a fresh context. A green test suite cannot tell the reviewer whether the accepted behavior was tested in the first place.
4. **Close the loop.** Move back to `in-progress` if the reviewer asks for a fix. Rerun verification for the final diff. If there's manual acceptance, record what was checked, by whom, and the outcome. Mark `done` when the handoff is ready, not when it has merged.

### Try the same loop by hand

From a project root with the initial harness files committed:

```sh
tree=$(python3 .harness/harness.py worktree new greeting)
cd "$tree"
python3 .harness/harness.py task new greeting --title "Handle blank names"
# Fill in tasks/greeting/BRIEF.md.
python3 .harness/harness.py task status greeting in-progress
# Implement and test in this checkout, then:
python3 .harness/harness.py verify --task greeting
python3 .harness/harness.py task status greeting in-review
# Give the diff and brief to a fresh reviewer, then record the result in HANDOFF.md.
python3 .harness/harness.py task status greeting done
```

Use `/agent` in Copilot CLI to select a role if you want to drive each handoff yourself. For a prompt run, pass the namespaced role, e.g. `--agent agent-harness:harness-reviewer`. Review in a fresh session in the task worktree and supply the diff. From the primary checkout, `worktree remove greeting` removes a clean task checkout, not its branch. Don't remove a worktree with local data you still need.

When verification refuses a transition, treat it as information: the checks didn't pass on the current inputs. When the same obstacle occurs twice, write a local `feedback new` note and decide whether the right fix is a project check, better docs, or a shared harness improvement.
