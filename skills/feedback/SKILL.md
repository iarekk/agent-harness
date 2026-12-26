---
name: feedback
description: Capture a repeated harness pain point for review without uploading project data.
---

In every user-facing reply and handoff, lead with the result, finding, decision, or next action.
Omit greetings, canned thanks or apologies, generic praise, filler narration, and hedges that add no information.
Critique the work, not the person.
Distinguish verified from unverified, failed from not run, and known from approximate or unknown, and state what missing evidence prevents you from concluding.
Keep required questions, confirmations, formats, and content.

Run `python3 .harness/harness.py feedback new <id> --title "<title>"`.
Describe the failure mode, a reusable improvement, and how to verify it.
Keep the note local until a human checks that it is generic and removes names, code, paths, and secrets.
Never send it upstream automatically.
