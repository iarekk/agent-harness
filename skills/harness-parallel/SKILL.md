---
name: harness-parallel
description: Split independent coding tasks into separate worktrees and coordinate their handoffs.
---

Draw the dependency boundary first. Parallelize only tasks with independent acceptance criteria and little write overlap; sequence shared schema or interface changes first. From a committed base create `worktree new <id>` for each. Give each worker an explicit cwd, scope, and check set. Worktrees isolate edits, not ports, databases, credentials, or permissions; allocate any shared runtime resources separately. Re-verify a task after rebasing it. Never merge across workers automatically.
