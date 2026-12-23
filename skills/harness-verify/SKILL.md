---
name: harness-verify
description: Run project checks and refresh task evidence before moving a task to review or done.
---

From the correct worktree run `python3 .harness/harness.py verify --task <id>` (or `verify` for a baseline without task evidence). In the harness source repo use `engine/harness.py` instead. Read the check outcomes. Fix failures, not the gate, and rerun after changes. For UAT or version policy, use the project-specific criteria from the brief and record separate human checks. Never hand-edit evidence.
