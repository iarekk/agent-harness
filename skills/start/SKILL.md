---
name: start
description: Open a task from an approved brief by creating its worktree and task record, committing the brief, and moving it to in-progress.
---

You are the coordinator. Run every command yourself; never ask the user to open a terminal.

0. **Preflight.** Run `python3 .harness/harness.py doctor` from the primary checkout before anything else, so publishing problems surface now rather than at PR time. Stop on any failure and give the fix: unlock the key (`!ssh-add`), set a GitHub no-reply `user.email`, or run the `harness:setup` skill if the engine is outdated or obsolete `tasks/` records are committed. Mention advisories, such as a non-no-reply email or no required CI checks, in one line.
1. Get a task id (lowercase slug), a title, the track (`small`, or `feature` for API, design, or rollout decisions), and an optional base branch. Ask only for what the request and conversation don't settle.
2. Use the approved brief from this conversation. If a decision is still open, ask the user before writing anything.
3. From the project's primary checkout run `python3 .harness/harness.py worktree new <id>`, adding `--base <branch>` if requested. If the engine warns that the base isn't merged into the default branch, stop and ask the user to choose: start from the default branch instead, include the base's changes in this task's pull request, or stack the pull request on the base (pass the same `--base` to `task new`). It creates the branch from the project's `harness.json` pattern (default `iarekk/<id>`) and prints the worktree path. If the project opts into `{user}/{id}` and the engine asks for a branch owner, have the user choose one, then run `git config --global harness.user <login>`.
4. In that worktree run `python3 .harness/harness.py task new <id> --title "<title>" --track <track>`, adding `--base <branch>` when the pull request should target something other than the default branch. It prints the documents folder, `.harness/tasks/<id>/` in the worktree; it refuses an id that already has committed documents, so choose another. Write the brief to its `BRIEF.md`: goal and scope, acceptance criteria with exact expected examples, and for feature work the decisions in "Design and rollout". Record each decision as made, not as an open question: what was chosen, why, and which alternatives were rejected, in the user's approved wording. The pull request description is built from this section. The brief is public once pushed: no secrets, local paths, or private data.
5. Commit `BRIEF.md` and the `HANDOFF.md` stub as the first commit on the task branch (`git add .harness/tasks/<id> && git commit -m "Brief: <title>"`), so later changes to the contract show up in the diff.
6. Run `python3 .harness/harness.py task status in-progress` from the worktree.
7. Tell the user the worktree path and give one line to paste: `/cwd <path>`. Suggest the next step: implement with `harness:implementer`, or invoke `/harness` to continue.

Don't edit project source, commit anything but the brief and handoff stub, or push in this step.
