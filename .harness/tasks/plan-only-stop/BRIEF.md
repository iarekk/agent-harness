# Brief

## Goal and scope

- Budget: 30 minutes, unlimited tokens

`/harness` can stop once the brief is approved, without creating anything, and the workflow docs show the one-prompt path first.

In scope:
- a plan-only stop in `skills/harness/SKILL.md` step 1, with a matching "not yet" sentence in `skills/start/SKILL.md` step 1;
- reworking the usage section of `docs/WORKFLOW.md` and the matching subsection of `docs/CONCEPTS.md`;
- a "plan only" steering phrase in `docs/REFERENCE.md`;
- a patch version bump.

Out of scope:
- engine changes beyond `VERSION`;
- a new status, artifact or ADR, or persisting the brief anywhere;
- changes to the state diagram or flowchart;
- new tests;
- a UAT scenario;
- `docs/UAT.md`, `README.md`, and steering phrases in `skills/task/SKILL.md`.

Decisions:
- The stop keeps the brief in the conversation only, with no new artifact, so the workflow contract and ADRs are unchanged. Rejected: a git-ignored draft file, deferred until it's needed.
- `harness:start` also honors "not yet" for the track, because "Where you decide" names it as a skill that asks for the track.
- "plan only" is not added to `harness:task`, which maps status changes for an existing task; REFERENCE is the user-facing phrase list.
- Acceptance is by reading, because skills can't be run live before merge and `/skills reload`; a post-merge smoke run is noted in the handoff.

Version: patch, 0.13.1 -> 0.13.2, because `skills/` is not version-exempt and the change adds an optional stop with no new command, status or config key.

## Acceptance criteria

1. **Plan-only stop.**
   `skills/harness/SKILL.md` step 1 says the coordinator stops once the brief is approved when the request asks to plan without opening a task, quoting "plan only", "don't open it yet" and "just the brief", or when the user answers "not yet" when asked for the track.
   Steps 2–7 are unchanged except that step 2 continues on "open it".
2. **What the stop shows.**
   On stopping, the coordinator shows the final approved brief in full and gives both ways to continue: `open it`, or `/harness:start <id> --track <small|feature>`.
   It creates no worktree, task record or commit, and doesn't run `worktree new` or `task new`.
   It says the brief exists only in this conversation.
3. **Closing line.**
   The stop message ends close to: `To open it here, say "open it" or run /harness:start <id> --track <small|feature>. In a new conversation, paste this brief first.`
4. **"Not yet" in `harness:start`.**
   `skills/start/SKILL.md` step 1 gains one sentence: if the user answers "not yet" to the track, stop before step 3, create nothing, show the approved brief, and say how to continue, as the `harness` skill describes.
   Nothing else in that skill changes.
5. **One-line prompts in WORKFLOW.**
   Under "Use it for small, medium and large work", Small, Medium and Large each start their first prompt block with a single `/harness <request>` line:
   - Small: `/harness Trim surrounding whitespace from the name before formatting the greeting; a blank name should say "Hello, stranger!".`
   - Medium: `/harness Add a CSV export to the report page, and name any decision about the file format or column names that later work will depend on.`
   - Large: `/harness Split the reporting dashboard into independently shippable tasks; plan only.`, followed by a separate block per task, such as `/harness Build the dashboard data endpoint from that split.`
6. **What the coordinator asks.**
   The section lists once, in order: approve the brief; the track, where "not yet" stops with the brief; the budget; approvals for flagged high-risk categories; then paste the `/cwd <path>` line and send `/harness` to continue.
   The old paragraph about pasting `/cwd` after `/harness:start` is replaced.
7. **Large.**
   It says the plan-only request returns the split without opening a task, and each task then opens with its own `/harness <request>` and track.
   It keeps the guidance to merge a task before starting one that depends on it, the `ship it` example, and that nothing links the tasks.
8. **Medium and Small.**
   Medium keeps the `feature`-versus-`small` guidance and the steering block (`where are we` / `extend the budget` / `send it back`).
   Small keeps the `open a PR` / `merge it` block.
9. **Drive each step yourself.**
   A `### Drive each step yourself` subsection after Large shows the `/agent harness:planner` → `/agent` (choose **Default**) → `/harness:start <id> --track …` + `/harness` sequence, with example lines `/agent harness:planner`, `/harness:start trim-names --track small` and `/harness`.
   It lists exactly two use cases: shaping a brief over many turns in the planner's own context, which keeps the coordinator's conversation short; and opening an already approved brief with a chosen id and track in one command.
   It doesn't mention subagents being unavailable, and no other `/agent harness:planner` line remains in the section.
10. **Track row.**
    The "Where you decide" Track row names `harness:harness` / `harness:start` and says, close to: `When opening the task: small, or feature when a lasting design or rollout decision is needed; "not yet" stops with the approved brief and creates nothing.`
    Other rows, the state diagram and the flowchart are byte-identical to `main`.
11. **CONCEPTS.**
    In "Drive the loop from one Copilot window", step 1 is sending `/harness <describe the feature>` then settling decisions and approving the brief; step 2 is the coordinator asking for the track (or "not yet"), the budget and approvals, then pasting `/cwd`; step 3 is sending `/harness` to continue.
    It links `WORKFLOW.md#drive-each-step-yourself` for the manual path, and the budget, watchdog and steering content stays.
12. **Steering phrase.**
    `docs/REFERENCE.md` `## Steering phrases` gains the row `| "plan only", "just the brief", "don't open it yet" | It stops after you approve the brief, shows it and how to open it, and creates nothing. |`, and its intro adds `harness:harness` to the skills that map phrases.
13. **Version, style and tests.**
    `engine/harness.py` has `VERSION = "0.13.2"` and `plugin.json` has `"version": "0.13.2"`.
    Every changed Markdown line holds one sentence.
    `python3 -m unittest discover -s tests` passes, including `tests/test_docs.py`, and `python3 .harness/harness.py version check` reports one patch step.

## Risk and approvals

None.
