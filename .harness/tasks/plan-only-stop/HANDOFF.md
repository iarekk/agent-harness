# Handoff

## Changes and evidence

Changes (uncommitted in the worktree; the coordinator owns commits):
- `skills/harness/SKILL.md` step 1: appended the user-approved plan-only stop (four lines); steps 2–7 unchanged.
- `skills/start/SKILL.md` step 1: appended the user-approved "not yet" sentence; nothing else changed.
- `docs/WORKFLOW.md`: Track row now names `harness:harness` / `harness:start` and the "not yet" stop; the usage section's intro lists, in order, brief approval, track ("not yet"), budget, high-risk approvals, then `/cwd` and `/harness`, replacing the old `/cwd`-after-`/harness:start` paragraph.
  Small, Medium and Large start with the one-line `/harness <request>` prompts from the brief; Large uses "plan only" for the split, then one `/harness` per task, and keeps the merge-before-dependents guidance, `ship it` and the no-linking note.
  New `### Drive each step yourself` subsection after Large with the planner → `/agent` (**Default**) → `/harness:start trim-names --track small` + `/harness` path and exactly the two use cases.
- `docs/CONCEPTS.md` "Drive the loop from one Copilot window": steps 1–3 rewritten to the `/harness <describe the feature>` path; added a link to `WORKFLOW.md#drive-each-step-yourself`; budget, watchdog and steering text kept.
- `docs/REFERENCE.md` `## Steering phrases`: intro adds `harness:harness`; new "plan only" row as specified.
- Version 0.13.1 -> 0.13.2 in `engine/harness.py` and `plugin.json`.

Focused checks:
- `PYTHONPATH=tests python3 -m unittest test_docs`: passed, 8 tests OK.
- `python3 .harness/harness.py version check`: exit 0, but printed "Only exempt paths changed since origin/main; no bump required".
  It compares `HEAD` with the merge-base, and the changes aren't committed yet, so this run does NOT confirm criterion 13's "one patch step"; rerun after the coordinator commits.
- Read-only script comparison with `main`: the state diagram, the flowchart and every "Where you decide" row except Track are byte-identical.

Skipped:
- Full suite (`python3 -m unittest discover -s tests`) and `verify --task`: not run, per instructions; the coordinator owns them.

Remaining risks:
- Acceptance is by reading; skills take effect only after merge and `/skills reload`, so a post-merge smoke run of `/harness ... plan only` and of a "not yet" track answer is still needed.
- The approved closing line in the harness skill has two sentences on one line inside a code span, as the user specified.

## Review and disposition

- The independent review found no blocking findings; all 13 criteria held on reading.
- Its non-blocking notes on `skills/harness/SKILL.md` step 1 were addressed:
  - "not yet" now says the track is asked in step 2;
  - a plan-only split shows each task's scope instead of a single brief, still says nothing was created, and ends with opening each task by its own `/harness <request>`, merging dependencies first.
  
  A re-review of those edits found no blocking findings.
  The coordinator then applied the re-review's suggested wording ("instead of a single brief, still say that nothing was created"), which is wording only.
- Left as is:
  - CONCEPTS line 58 still names only `harness:task` and `harness:pr` for status-change phrases, which is accurate, because "plan only" is not a status change;
  - a split requested without "plan only" is outside this brief.
- The coordinator ran `python3 .harness/harness.py verify --task` after each change; the full suite passed every time.
- Disposition: no blockers, for `engine: 0.13.2` and `fingerprint: c035d5d84228c0b6bfe03ffe0b8b0e562b380409b97201f111e91e069a4d09e7`.

## User acceptance

Passed by reading on commit fc5074e: all 13 criteria.
A paper walk-through of the Small, Medium, Large, plan-only, "not yet", "open it" and manual flows matched the skills step for step.
`test_docs` passed (8 tests), `version check` reported `0.13.1 -> 0.13.2 (patch)`, and both mermaid blocks and the other table rows are byte-identical to `main`.
Deferred: a live smoke run of `/harness … plan only` and a "not yet" track answer, because skills take effect only after merge and `/skills reload`.
Non-blocking wording notes for later:
- the WORKFLOW question list omits the task id and title, which `harness:start` may ask for;
- the split's closing line doesn't say what to do in a new conversation;
- step 1 says "once the brief is approved" while a split has no single brief;
- "not yet" in `harness:start` points to "open it", which is defined in the `harness` skill.

## Time and usage

- Track: small, 13 acceptance criteria
- Elapsed: 10 minutes
- Tokens: about 3,027,000 (approximate)
- Budget: 30 minutes, unlimited tokens
- Overruns: none

## Pull request

https://github.com/iarekk/agent-harness/pull/21
