---
name: pr
description: Open, update, and merge the pull request for a ready harness task, then clean up. Use when the user says "open a PR", "ship it", "merge when green", "address the PR feedback", "fix the review comments", or "merge it".
---

You are the coordinator.
Run `git`, `gh`, and the harness engine yourself.
Work from the task worktree on the task's recorded branch (`task show`).
This skill targets GitHub through `gh`; on other hosts, say so and stop at a pushed branch.

## Open the pull request

1. The task must be `ready`: checks passed, review accepted, acceptance passed or skipped, work committed.
   Otherwise get it there with the `harness:task` skill first.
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
   - **Verification**: brief results, including the user acceptance outcome from `HANDOFF.md`: which scenarios passed, or that acceptance was skipped and why.
   Leave out harness internals, local paths, statuses, agent workflow, and follow-up suggestions.
4. For feature tasks, or any task with recorded decisions or approvals, have `harness:reviewer` check the draft against `BRIEF.md`, `HANDOFF.md`, and the change.
   Create the patch for it first: from the task worktree run `python3 .harness/harness.py review patch` with `--include` for each untracked file that belongs to the change (normally none, since the work is committed), resolve every file on its `Untracked, not included:` list (include it, or say why it isn't part of the change), and pass the patch path plus the patch inline when it's at most 50 KB (otherwise its per-file status lines and size).
   If `python3 .harness/harness.py review patch --help` fails (an older vendored engine), or `review patch` itself fails (for example on Git older than 2.28), pass the diff against the PR's base instead.
   Fix every accuracy finding before publishing.
5. Run `gh pr create --head <branch> --base <base> --title <title> --body-file <draft>`.
   Use the task's `base` if it has one, or the repository default branch otherwise.
6. Run `task status in-pr`, record the PR URL in `HANDOFF.md`, then commit and push that record-only change right away (it doesn't make the evidence stale).

## Address feedback

1. Collect everything that's open: failing checks (`gh pr checks`), reviews and comments from bots and people (`gh pr view --comments`), and unresolved review threads (`gh api graphql`, `reviewThreads` with `isResolved`).
2. Triage each item as fix, question, or decline.
   Ask the user before declining a human reviewer's request or going beyond the approved brief.
3. Run `task status in-progress`.
   Make the fixes, using `harness:implementer` for anything non-trivial, then run `verify --task`.
4. Move to `in-review`.
   For small, local fixes, passing checks are enough: note in `HANDOFF.md` that no independent review was needed.
   Changes to behavior, API, or scope need an independent review first (the `harness:review` skill).
5. If a fix changes behavior, a decision, or scope, record the new decision and its reason in `BRIEF.md`, and note the fixes in `HANDOFF.md`.
6. Commit the fixes and document updates together.
7. Run acceptance per the `harness:uat` skill: rerun the scenarios the fix affects, or record a skip with a reason when none do.
   It records the outcome, commits the handoff, and ends at `ready`.
8. Push without force, then run `task status in-pr`.
   Update the PR description with `gh pr edit --body-file` if a decision or behavior changed, or if the acceptance outcome changed (its Verification section).
9. Reply to each thread you handled with what changed and the commit.
   Resolve bot threads you fixed; leave human threads for their author to resolve.

## Merge

Merge only when the user asks.
"Merge it", "merge when green", and "ship it" all mean: merge as soon as the checks allow, without asking again.

1. Check `gh pr view --json isDraft,mergeable,mergeStateStatus,reviewDecision,statusCheckRollup`.
   Stop and report if the PR is a draft, has failing checks, is missing a required approval, has unresolved threads, or has conflicts.
2. Reread the PR description against the final diff, `BRIEF.md`, and `HANDOFF.md`, and update it if decisions or behavior changed during review.
   It becomes the squash commit message.
   Commit and push any pending changes to `BRIEF.md` or `HANDOFF.md` and let checks rerun, so the worktree is clean and the documents reach the default branch.
3. Merge with `gh pr merge <number> --squash --subject "<PR title> (#<number>)" --body-file <description>`, so the commit carries the description even if the repository's squash setting differs.
   Choose how to wait for checks:
   - **Required checks and auto-merge allowed** (`doctor` shows both): add `--auto`.
     GitHub merges once the required checks pass.
     Then wait with `gh pr checks <number> --watch` and confirm the merge.
     Don't use `--required`: it doesn't see checks required by a ruleset.
   - **Checks run but aren't required:** don't use `--auto`, because GitHub would merge before they finish.
     Wait with `gh pr checks <number> --watch`, then merge if all passed.
   - **No checks at all:** say that "green" rests on local `verify` only, rerun `verify --task` on the PR head, then merge.
   Never use `--admin`, `--merge`, or `--rebase`, and never bypass branch protection.
   Report a failing check instead of merging.
4. Confirm the PR state is `MERGED` and run `task status merged`.
5. Suggest an ADR (the `harness:adr` skill) for a decision that constrains future work, such as an API shape, a policy, or a dependency, and the `harness:feedback` skill for repeated workflow friction.
   Ask before writing either.
   The brief and handoff stay committed, so this can wait until after cleanup.
6. Clean up from the primary checkout: `worktree remove <id>` removes the worktree, the local branch, and the task's local state; the committed brief and handoff stay in Git.
   If the primary checkout is clean and on the default branch, `git pull --ff-only`.
   Do this without asking after a "ship it"; otherwise offer it.
   `--keep-record` or `--keep-branch` keep those parts.
   The remote branch goes with the merge when the repository deletes branches on merge; otherwise delete it with `git push origin --delete <branch>`.

If the PR was merged or closed outside this session, record `merged` or `abandoned` to match.
Close a PR only when the user asks.
