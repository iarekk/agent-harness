---
name: harness-setup
description: Adopt or upgrade the harness in a Git project without overwriting existing project knowledge.
---

Find the reviewed shared harness checkout. From the project's Git root run `python3 /path/to/agent-harness/engine/harness.py init`. Choose `--profile generic` for a mixed repository and populate `harness.json` with the project's real checks. Explain each proposed command before the first run. Confirm `doctor` and `verify`, fill the architecture map, and review the adoption diff before committing.

To upgrade, use the reviewed newer checkout's `engine/harness.py upgrade` from the project root. Compare the changes to the engine and managed `AGENTS.md` block; do not overwrite project configuration. Verify before committing.
