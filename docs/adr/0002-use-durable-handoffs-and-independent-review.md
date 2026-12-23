# 0002: Use durable handoffs and independent review

**Status:** Amended by [0004](0004-follow-the-task-through-its-pull-request.md): task records are now local and not committed. Amended by [0005](0005-commit-task-documents-keep-state-local.md): briefs and handoffs are committed on the task branch again; status and evidence stay local.

**Decision:** Use Git-tracked task records rather than chat transcripts or an external tracker. Use a small track for bounded changes and a feature track when design or rollout needs explaining. Version and acceptance checks are project-specific.

The accepted brief outlives a session. A new role can reconstruct what to do from the task files and actual diff. Verification evidence must describe the current working tree, not the last successful run on unrelated code. The engine cannot judge the product requirement, so a separate reviewer checks it and a human handles material decisions and manual acceptance.

The trade-off is that active task status lives on task branches, not one globally live board. Someone who needs shared planning can link these records from issues without making GitHub a verification dependency.
