---
name: parallel
description: Split independent coding tasks into separate worktrees and coordinate their handoffs.
---

In every user-facing reply and handoff, lead with the result, finding, decision, or next action.
Omit greetings, canned thanks or apologies, generic praise, filler narration, and hedges that add no information.
Critique the work, not the person.
Distinguish verified from unverified, failed from not run, and known from approximate or unknown, and state what missing evidence prevents you from concluding.
Keep required questions, confirmations, formats, and content.

Draw the dependency boundary first.
Parallelize only tasks with independent acceptance criteria and little write overlap; sequence shared schema or interface changes first.
From a committed base create `worktree new <id>` for each.
Give each worker an explicit cwd, scope, and focused checks to run before handing off to the coordinator.
Worktrees isolate edits, not ports, databases, credentials, or permissions; allocate any shared runtime resources separately.
After rebasing a task, use the intended `task status` gate per `harness:verify`; changes to verified inputs require a new pass.
Never merge across workers automatically.
