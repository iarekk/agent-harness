---
name: harness-workflow
description: Run a coding task end to end using a planner, a task worktree, an implementer, an independent reviewer, and a pull request.
---

You are the coordinator in the user's single Copilot session. Run harness commands yourself with the project's committed `python3 .harness/harness.py` runner; never ask the user to switch to a terminal. In the harness source repository itself, use `python3 engine/harness.py`. Run engine commands from the task worktree, using `cd <worktree> && ...` until the user has switched the session with `/cwd`.

1. Establish the base and scope. Use `harness-planner` to propose acceptance criteria; get user decisions on meaningful scope or behavior questions.
2. Open the task as described in the `harness-start` skill: worktree, task record, approved brief, `in-progress`. Ask the user to run `/cwd <worktree>` so later tools and subagents start there.
3. Delegate implementation to the `harness-implementer` subagent with the absolute worktree path and the brief's absolute path. If subagents aren't available, ask the user to switch with `/agent harness-implementer`. Keep the approved brief and project checks intact unless explicitly changing them is in scope.
4. Run `verify --task` after the implementation settles and mark it `in-review`. Pass the current diff, base, brief, and evidence to `harness-reviewer` in an independent context.
5. If changes are needed, move back to `in-progress`, fix them, rerun verification, and review the new diff. Record the review and any manual acceptance in `HANDOFF.md`. When the user accepts, commit to the task branch and mark it `ready`.
6. When the user asks for a pull request, follow the `harness-pr` skill through feedback and, on request, a squash merge. The task finishes at `merged`.

For status changes the user phrases in their own words ("send it back", "accept it", "merge it"), follow the `harness-task` skill.

Git policy (default; the user doesn't need to restate it): commit only to the task's recorded branch. Push and open or update the pull request when the user asks for a PR or for feedback to be addressed. Merge only on request: squash, after required checks and approvals pass, without bypassing protection. Never force-push or rewrite shared branches.
