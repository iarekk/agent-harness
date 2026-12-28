---
name: start
description: Open a task from an approved brief by creating its worktree and task record, committing the brief, and moving it to in-progress.
---

You are the coordinator.
In every user-facing reply and handoff, lead with the result, finding, decision, or next action.
Omit greetings, canned thanks or apologies, generic praise, filler narration, and hedges that add no information.
Critique the work, not the person.
Distinguish verified from unverified, failed from not run, and known from approximate or unknown, and state what missing evidence prevents you from concluding.
Keep required questions, confirmations, formats, and content.

Run every command yourself; never ask the user to open a terminal.

0. **Preflight.**
   Run `python3 .harness/harness.py doctor` from the primary checkout before anything else, so publishing problems surface now rather than at PR time.
   Stop on any failure and give the fix: unlock the key (`!ssh-add`), set a GitHub no-reply `user.email`, or run the `harness:setup` skill if the engine is outdated or obsolete `tasks/` records are committed.
   Mention advisories, such as a non-no-reply email or no required CI checks, in one line.
1. Get a task id (lowercase slug), a title, the track (`small`, or `feature` for API, design, or rollout decisions), and an optional base branch.
   A bare "open it" after a single-brief plan-only close follows "Resume a single-brief proposal" below before any write.
   A pasted `/harness:start` command with a concrete slug and track supplies those values without a separate confirmation; follow the normal budget step.
   Ask only for what the request and conversation don't settle.
   If the user answers "not yet" to the track, stop before step 3 and use the `harness` skill's plan-only close.
2. Use the approved brief from this conversation.
   If a decision is still open, ask the user before writing anything.
3. From the project's primary checkout run `python3 .harness/harness.py worktree new <id>`, adding `--base <branch>` if requested.
   If the engine warns that the base isn't merged into the default branch, stop and ask the user to choose: start from the default branch instead, include the base's changes in this task's pull request, or stack the pull request on the base (pass the same `--base` to `task new`).
   It creates the branch from the project's `harness.json` pattern (default `iarekk/<id>`) and prints the worktree path.
   If the project opts into `{user}/{id}` and the engine asks for a branch owner, have the user choose one, then run `git config --global harness.user <login>`.
4. **Offer a budget.**
   Ask for a time budget: `1h`, `2h`, `3h`, or `estimate` (recommended), or a whole number of minutes, or `unlimited` (`1h` is 60 minutes, `2h` 120, `3h` 180).
   End the turn after asking and wait for a real answer from the user before running `task new`; never infer the time budget or select a default for the user.
   If the interactive question form is unavailable, ask in a plain reply and still end the turn.
   On "open it", do this before step 3 and reuse the answer here without asking twice.
   Tokens default to `unlimited`; ask about a token budget only if the user raises one.
   Budgets are advisory: the `harness` skill warns at 80% and asks at 100%, and nothing is stopped without the user's agreement.
   For `estimate`, compute it with the rule below and show the user its basis before they choose.
5. In that worktree run `python3 .harness/harness.py task new <id> --title "<title>" --track <track> --time-budget <minutes|unlimited> --token-budget <n|unlimited>`, always passing both flags (for example `--time-budget 120 --token-budget unlimited`), and adding `--base <branch>` when the pull request should target something other than the default branch.
   It prints the documents folder, `.harness/tasks/<id>/` in the worktree; it refuses an id that already has committed documents, so choose another.
   Write the brief to its `BRIEF.md`, keeping the `- Budget: …` line that `task new` wrote as the first line of `## Goal and scope`: goal and scope, acceptance criteria with exact expected examples, and for feature work the decisions in "Design and rollout".
   On both tracks, require a proof level (automated test, device-only check, or document inspection) and evidence source per criterion.
   Include an explicit Device gate naming residual observations requiring a device, or None; prefer automated UI tests and do not duplicate them as device preflights.
   Record each decision as made, not as an open question: what was chosen, why, and which alternatives were rejected, in the user's approved wording.
   The pull request description is built from this section.
   If the project configures `version` in `harness.json`, state the planned bump level (patch, minor, or major) and why, as the user approved it.
   Under "Risk and approvals" list the high-risk categories the planner flagged and what each change touches, or leave "None."
   (`task approve` removes that lone placeholder when it adds the first approval).
   The brief is public once pushed: no secrets, local paths, or private data.
6. Check that the brief's first line under `## Goal and scope` is the `- Budget: …` line matching the chosen values.
   If the rewrite dropped it, run `python3 .harness/harness.py task budget --time <minutes|unlimited> --tokens <n|unlimited>` from the worktree to restore it.
   Then commit `BRIEF.md` and the `HANDOFF.md` stub as the first commit on the task branch (`git add .harness/tasks/<id> && git commit -m "Brief: <title>"`), so later changes to the contract show up in the diff.
7. **High-risk approvals.**
   For each category flagged under "Risk and approvals" (`auth`, `payments`, `data-deletion`, `secrets`, `migrations`, `production-config`, `major-version`), tell the user what the task will change there and ask for their explicit agreement.
   Only on an explicit yes run `python3 .harness/harness.py task approve <category> --by "<user's name>" --note "<the user's words, quoted>"` from the worktree; never approve on your own judgment or on an ambiguous answer.
   If the user declines, stop and revise the brief.
   When the user approves a major version bump, record it as `major-version`; the version gate requires that line.
   Commit the brief (`git commit -m "Approve <category>" .harness/tasks/<id>/BRIEF.md`).
   Only the coordinator runs `task approve`.
8. Run `python3 .harness/harness.py task status in-progress` from the worktree.
9. Tell the user the worktree path and give one line to paste: `/cwd <path>`.
   Suggest the next step: implement with `harness:implementer`, or invoke `/harness` to continue.

## Resume a single-brief proposal

A bare "open it" requests continuation; it is not confirmation of the proposed slug or track and does not choose a budget.
Until both questions below have been answered and the final check passes, use only read-only commands: no `worktree new`, `task new`, file or configuration edits, or commits.

1. **Offer editable defaults and wait.**
   Run the read-only preflight in step 0, then use the `harness` skill's read-only collision check for the proposed slug and base.
   If occupied, name the collision, check a replacement, and offer it instead of the original slug.
   If the collision is unresolved or any check is unverified, report the blocker and stop without creating anything.
   Present the checked slug and proposed track as editable defaults, ask the user to confirm or provide edits, and end the turn without writes.
   Require a response after the offer that confirms both values, either as offered or with explicit edits; silence and another bare "open it" do not count.
2. **Ask for the budget and wait.**
   After confirmation, check any edited slug or base and handle occupied, unresolved, or unverified results as in step 1 of this section.
   Once the confirmed values are clear, ask the time budget question from step 4 and end the turn without writes.
   For the estimate, read committed handoff samples from the chosen start base instead of creating a worktree.
   If the interactive question form is unavailable at either step, state the required input in a plain reply and end the turn without writes.
3. **Recheck before creating.**
   After the user gives an explicit time budget answer, recheck the confirmed slug and selected base immediately before step 3 of normal start.
   If the slug is now occupied, return to the editable-defaults question with a checked replacement and end the turn; never silently substitute it.
   If a collision remains unresolved or a check is unverified, stop without creation.
   Resume normal start only when the recheck passes, with the confirmed values and the user's budget answer.

**Estimate rule.**
Show the user the basis, never just a number.
- **n**: the number of top-level numbered items under `## Acceptance criteria` in the approved brief (the planner reports it with the track).
- **Samples**: every `.harness/tasks/*/HANDOFF.md` in the worktree (or in the committed start base before a worktree exists) whose `## Time and usage` section has a `- Track: <track>, <count> acceptance criteria` line with the same track and a positive count, and a parseable `- Elapsed: <M> minutes` line.
  Each sample gives a rate of M divided by its criteria count.
  Handoffs without that section are not samples.
- **Rate**: with 3 or more samples, the median sample rate; otherwise 10 minutes per criterion for `small` and 15 for `feature`.
- **Estimate**: rate × n, rounded up to a multiple of 30 minutes, at least 30.

Example: a `feature` brief with 11 criteria and no samples gives `Estimate: 180 minutes (15 min × 11 criteria, default rate; 0 past samples)`.
With samples, name them, for example `Estimate: 120 minutes (9.5 min × 11 criteria, median of 4 past samples)`.

Don't edit project source, commit anything but the brief and handoff stub, or push in this step.

If an implementer or reviewer later reports an unflagged high-risk category, stop, describe the change to the user, and record their explicit agreement the same way before the work continues.
`ready` and `in-pr` fail when files matching `harness.json` `approvals` globs changed without a committed approval for that category.
