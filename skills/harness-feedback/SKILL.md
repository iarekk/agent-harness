---
name: harness-feedback
description: Capture a repeated harness pain point for review without uploading project data.
---

Run `python3 .harness/harness.py feedback new <id> --title "<title>"` (use `engine/harness.py` in the harness source repo). Describe the failure mode, a reusable improvement, and how to verify it. Keep the note local until a human checks that it is generic and removes names, code, paths, and secrets. Never send it upstream automatically.
