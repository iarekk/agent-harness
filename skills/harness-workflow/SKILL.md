---
name: harness-workflow
description: Run a coding task end to end using a planner, a task worktree, an implementer, and an independent reviewer.
---

Use the project root and its committed `python3 .harness/harness.py` runner. In the harness source repository itself, substitute `python3 engine/harness.py`.

1. Establish the base and scope. Use `harness-planner` to propose acceptance criteria; get user decisions on meaningful scope or behavior questions.
2. Make an isolated checkout with `worktree new <id>`. In it, run `task new <id> --title "<title>"` (add `--track feature` for design-heavy work), fill `BRIEF.md`, and run `task status <id> in-progress`.
3. Give `harness-implementer` the exact worktree and accepted brief. Use a separate session rooted there if the agent cannot use that cwd. Keep the approved brief and project checks intact unless explicitly changing them is in scope.
4. Run `verify --task <id>` after the implementation settles and mark it `in-review`. Pass the current diff, base, and task files to `harness-reviewer` in an independent context.
5. If changes are needed, move back to `in-progress`, fix them, rerun verification, and review the new diff. Record the review and any manual acceptance in `HANDOFF.md` before marking it `done`.

`done` means the task handoff is ready, not that it has been published or merged. Commit to the task branch if authorized. Push and open a PR only when requested. A human owns merging.
