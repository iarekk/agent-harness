---
name: harness-pr
description: Open, update, and merge the pull request for a ready harness task. Use when the user says "open a PR", "ship it", "address the PR feedback", "fix the review comments", or "merge it".
---

You are the coordinator. Run `git`, `gh`, and the harness engine yourself. Work from the task worktree on the task's recorded branch (`task show`). This skill targets GitHub through `gh`; on other hosts, say so and stop at a pushed branch.

## Open the pull request

1. The task must be `ready`: checks passed, review accepted, work committed. Otherwise get it there with the `harness-task` skill first.
2. Push the recorded branch with `git push -u origin <branch>`. If authentication fails, ask the user to unlock their key (e.g. `!ssh-add`); never change remotes or credentials.
3. Run `gh pr create --head <branch> --base <base>`. Use the task's `base` if it has one, or the repository default branch otherwise. Write the title and body for human reviewers: what changed and why, its impact, and brief verification results. Draw on `BRIEF.md` and `HANDOFF.md` but leave out harness internals, task ids, local paths, statuses, agent workflow, and follow-up suggestions.
4. Run `task status in-pr` and record the PR URL in `HANDOFF.md`.

## Address feedback

1. Collect everything that's open: failing checks (`gh pr checks`), reviews and comments from bots and people (`gh pr view --comments`), and unresolved review threads (`gh api graphql`, `reviewThreads` with `isResolved`).
2. Triage each item as fix, question, or decline. Ask the user before declining a human reviewer's request or going beyond the approved brief.
3. Run `task status in-progress`. Make the fixes, using `harness-implementer` for anything non-trivial, then run `verify --task`.
4. For small, local fixes, passing checks are enough: move to `in-review` and note in `HANDOFF.md` that no independent review was needed. Changes to behavior, API, or scope need an independent review first (`harness-review`).
5. Commit the fixes, run `task status ready`, push without force, then `task status in-pr`.
6. Reply to each thread you handled with what changed and the commit. Resolve bot threads you fixed; leave human threads for their author to resolve.

## Merge

Merge only when the user asks.

1. Check `gh pr view --json isDraft,mergeable,mergeStateStatus,reviewDecision,statusCheckRollup`. Stop and report if the PR is a draft, has failing or pending required checks, is missing a required approval, has unresolved threads, or isn't mergeable. If the PR has no CI checks at all, say that "green" rests on the local `verify` evidence only, and rerun `verify --task` on the PR head before merging.
2. Run `gh pr merge <number> --squash`. Never use `--admin`, `--merge`, or `--rebase`, and never bypass branch protection.
3. Confirm the PR state is `MERGED`, run `task status merged`, and record the merge commit in `HANDOFF.md`. Offer to remove the worktree from the primary checkout with `worktree remove <id>`.

If the PR was merged or closed outside this session, record `merged` or `abandoned` to match. Close a PR only when the user asks.
