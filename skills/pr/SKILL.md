---
name: pr
description: Open, update, and merge the pull request for a ready harness task, then clean up. Use when the user says "open a PR", "ship it", "merge when green", "address the PR feedback", "fix the review comments", or "merge it".
---

You are the coordinator.
In every user-facing reply and handoff, lead with the result, finding, decision, or next action.
Omit greetings, canned thanks or apologies, generic praise, filler narration, and hedges that add no information.
Critique the work, not the person.
Distinguish verified from unverified, failed from not run, and known from approximate or unknown, and state what missing evidence prevents you from concluding.
Keep required questions, confirmations, formats, and content.

Run `git`, `gh`, and the harness engine yourself.
Work from the task worktree on the task's recorded branch (`task show`).
This skill targets GitHub through `gh`; on other hosts, say so and stop at a pushed branch.

## Open the pull request

1. The task must be `ready`: checks passed, review accepted, acceptance passed or skipped, work committed.
   Otherwise get it there with the `harness:task` skill first.
   Apply the full-run recovery check in `harness:verify` before publishing or advancing.
   If acceptance is missing or stale (`task show` reports acceptance, not verification freshness), return to `in-progress` for verification, review, and acceptance before publishing.
2. Push the recorded branch with `git push -u origin <branch>`.
   If authentication fails, ask the user to unlock their key (e.g. `!ssh-add`); never change remotes or credentials.
3. Draft the title and body for human reviewers.
   The squash commit takes the PR description as its message, and that's what most readers see, so keep a full summary even though the brief and handoff are committed.
   You may link the committed brief by its repository-relative path (`.harness/tasks/<id>/BRIEF.md`).
   Use these sections:
   - **Why**: the problem or goal.
   - **What changes**: behavior and impact, not a file list.
   - **Decisions**: for each approved decision in `BRIEF.md` "Design and rollout", plus any changed later and noted in `HANDOFF.md`: what was chosen, why, and the main alternatives rejected.
     Keep the approved meaning; don't add decisions that nobody made.
     If `BRIEF.md` "Risk and approvals" records approvals, list each one here: the category, who approved it, and the note.
     Omit the section only when there were no decisions and no approvals.
   - **Verification**: brief results, including the user acceptance outcome from `HANDOFF.md`: distinguish executed, carried-forward, failed, and not-run evidence with limitations, or that acceptance was skipped and why.
   Leave out harness internals, local paths, statuses, agent workflow, and follow-up suggestions.
4. For feature tasks, or any task with recorded decisions or approvals, have `harness:reviewer` check the draft against `BRIEF.md`, `HANDOFF.md`, and the change.
   Supply the final committed diff against the PR's base, or reuse the already-reviewed patch if it describes that change; give the current task documents separately.
   This accuracy check does not create or replace a bound task review; for a new task-review patch, go back through `harness:review` and its evidence gate.
   Fix every accuracy finding before publishing.
5. Run `gh pr create --head <branch> --base <base> --title <title> --body-file <draft>`.
   Use the task's `base` if it has one, or the repository default branch otherwise.
6. Run `task status in-pr`.
   If the transition refuses for missing or stale evidence or acceptance, follow `harness:task` and `harness:verify` rather than assuming the `ready` status or the handoff proves freshness.
   On success, record the PR URL in `HANDOFF.md`, then commit and push that record-only change right away (it doesn't make the evidence stale).

## Address feedback

1. Collect everything that's open: failing checks (`gh pr checks`), reviews and comments from bots and people (`gh pr view --comments`), and unresolved review threads (`gh api graphql`, `reviewThreads` with `isResolved`).
2. Triage each item as fix, question, or decline.
   Ask the user before declining a human reviewer's request or going beyond the approved brief.
3. Run `task status in-progress`.
   Make the fixes and run focused checks, using `harness:implementer` for anything non-trivial, and record exact check commands, outcomes, and skips in `HANDOFF.md`.
4. Apply the `in-review` gate and capture the passing evidence's engine and fingerprint per `harness:review`; the coordinator owns verification and its timeout policy.
   For small, local fixes, no independent review is needed, but record the reason and captured evidence pair in `HANDOFF.md` for that verified diff.
   Changes to behavior, API, or scope need an independent review and a bound disposition per `harness:review`.
5. If a fix changes behavior, a decision, or scope, record the new decision and its reason in `BRIEF.md`, and note the fixes in `HANDOFF.md`.
6. Commit the fixes and document updates together.
7. Run acceptance per `harness:uat`, including the review binding check even for a small fix.
   Use its bounded-fix ledger and dependency closure: rerun the failed step and dependent steps only with demonstrated independence, otherwise expand to affected scenarios or the relevant suite.
   Missing provenance or unbounded impact requires broader coverage, not an inherited pass; record a new aggregate outcome through `task uat`.
   Present scope, estimated cost or unknown, carry-forward rationale, and applicable choices before delegation at the existing 80% threshold or when cost exceeds remaining budget.
   Apply documented isolation and owner-authored maturity policy, or conservative sequential coverage when unavailable.
   Record a skip with a reason only under the UAT skip rules when no scenario applies or can be derived.
   It records the outcome, commits the handoff, and ends at `ready`.
8. Push without force, then run `task status in-pr`.
   Update the PR description with `gh pr edit --body-file` if a decision or behavior changed, or if the acceptance outcome changed (its Verification section).
9. Reply to each thread you handled with what changed and the commit.
   Resolve bot threads you fixed; leave human threads for their author to resolve.

## Merge

Merge only when the user asks.
"Merge it", "merge when green", and "ship it" all mean: merge as soon as the checks allow, without asking again.

1. Check `gh pr view <number> --json headRefOid,isDraft,mergeable,mergeStateStatus,reviewDecision,statusCheckRollup`.
   Stop and report if the PR is a draft, has failing checks, is missing a required approval, has unresolved threads, or has conflicts.
2. Reread the PR description against the final diff, `BRIEF.md`, and `HANDOFF.md`, and update it if decisions or behavior changed during review.
   It becomes the squash commit message.
   Commit and push any pending changes to `BRIEF.md` or `HANDOFF.md` and let checks rerun, so the worktree is clean and the documents reach the default branch.
   Only publish record-only updates on top of the matching recorded PR head; don't push divergent task work to make the SHAs match.
3. Validate the head after any document updates, before any merge path:
   - Apply the full-run recovery check in `harness:verify`; don't merge with an unresolved attempt on the validated inputs.
   - From the task worktree, `git branch --show-current` must match the branch recorded by `task show`, `git status --porcelain --untracked-files=normal` must be empty, and `git rev-parse HEAD` must equal the current `headRefOid` from GitHub.
     Save that validated SHA for the merge request.
   - Require `task show` to report `acceptance.current: true` with outcome `passed` or `skipped`.
     At its `state` path, require `uat.json` to agree with that outcome and `evidence.json` to have `passed: true` for this task.
     Their `engine` and `fingerprint` must both match the applicable review disposition in `HANDOFF.md`.
     `task show` alone does not establish passing evidence or a matching review.
   - If validation fails, stop and reconcile the branch or PR head through the existing task and PR flow.
     If the snapshot changed or the review or acceptance cannot be established, return through `in-progress`, review, and `harness:uat` before proceeding.
     A new verification pass alone cannot make a different snapshot mergeable.
4. Choose how to wait for checks:
   - **Required checks:** let GitHub enforce required checks, approvals, and any merge queue.
     Wait with `gh pr checks <number> --watch`; don't use `--required`, which can miss ruleset checks.
   - **Checks run but aren't required:** don't use `--auto`, because GitHub could merge before they finish.
     Wait with `gh pr checks <number> --watch`, then proceed if all passed.
   - **No checks at all:** say that "green" rests on local `verify` only, run a fresh `verify --task` on the PR head even if it has current evidence, and proceed only on a pass.
     Follow the logging and timeout policy in `harness:verify` so the PR head stays clean.
5. Immediately before merging, repeat the head and acceptance validation in step 3 against the same saved SHA; don't substitute a newer SHA after waiting or checking.
   Recheck the PR conditions in step 1.
   Query the PR's `isMergeQueueEnabled` and `isInMergeQueue` via `gh api graphql`, using the PR's base repository and number.
   Check the PR-level result, which describes its base ref regardless of whether a queue is enabled by a ruleset or by classic branch protection.
   If either field cannot be read, stop rather than assuming `gh pr merge` will merge immediately.
   An enabled queue can make `gh pr merge` enqueue even without `--auto`; if already queued, don't submit a second merge request.
   Use auto-merge or a required queue only if the host guarantees that the validated SHA is still the PR head at final merge time, not just when scheduling or entering the queue.
   If a queue is required and that guarantee cannot be established, report the blocker; do not enqueue or bypass protection.
   Otherwise, on branches without a required queue, wait for checks in-session when that deferred-merge guarantee is unavailable.
   Run `gh pr merge <number> --squash --match-head-commit <validated-sha> --subject "<PR title> (#<number>)" --body-file <description>`.
   If the head changes or the matched merge is refused, stop and revalidate through the existing workflow; never retry without the match.
   Never use `--admin`, `--merge`, or `--rebase`, and never bypass branch protection.
   Report a failing check instead of merging.
6. Confirm the PR state is `MERGED` at the validated head before running `task status merged`.
7. Suggest an ADR (the `harness:adr` skill) for a decision that constrains future work, such as an API shape, a policy, or a dependency, and the `harness:feedback` skill for repeated workflow friction.
   Ask before writing either.
   The brief and handoff stay committed, so this can wait until after cleanup.
8. Clean up from the primary checkout: `worktree remove <id>` removes the worktree, the local branch, and the task's local state; the committed brief and handoff stay in Git.
   If the primary checkout is clean and on the default branch, `git pull --ff-only`.
   Do this without asking after a "ship it"; otherwise offer it.
   `--keep-record` or `--keep-branch` keep those parts.
   The remote branch goes with the merge when the repository deletes branches on merge; otherwise delete it with `git push origin --delete <branch>`.

If the PR was merged or closed outside this session, record `merged` or `abandoned` to match.
Close a PR only when the user asks.
