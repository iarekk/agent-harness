# 0003: Isolate edits, not authority

**Status:** Amended by [0004](0004-follow-the-task-through-its-pull-request.md): task-branch commits are pre-authorized, and agents may squash-merge on request.

**Decision:** Use one Git worktree per task. The coordinator can authorize local task commits; push and pull requests need a separate request. Merging remains a human action. Run the initial version without a daemon, service provisioning, or automated merge queue.

Sharing a checkout lets concurrent work overwrite changes or test a mixed snapshot. A worktree prevents most working-directory contention without imposing a stack. It does not isolate shared tools, secrets, databases, or ports. Those boundaries belong to the project and the runtime permissions chosen by the operator.

Start with a serial loop to learn the handoffs. Parallelize tasks once their inputs and write scopes don't overlap.
