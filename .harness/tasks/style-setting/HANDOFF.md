# Handoff

## Changes and evidence

- Defaulted all five roles to result-first replies and handoffs that omit filler while preserving required content and meaningful uncertainty.
- Inlined the same reply guidance in every coordinator skill so fresh direct invocations do not need to run orchestration to load it.
- Added per-criterion review evidence and success/error coverage checks, plus applicable acceptance probes, without changing decision rules, gates, or Git policy.
- Made the single-brief plan-only and "not yet" close show the full conversation-only brief, a checked placeholder slug, and a copyable command with a concrete track.
- Added read-only collision checks for local task documents and state, the expected worktree path, and the configured local branch, with a fresh check on reopening.
- Updated workflow and UAT guidance, preserved generic start syntax and the multi-brief close, and bumped the engine and plugin to 0.14.0.
- No new approval category identified.

Focused checks, from the task worktree:

- `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -p test_docs.py` — passed, 11 tests after the review fix, including identical reply guidance in every direct skill and agent prompt, the copyable plan-only example, and unchanged generic syntax.
- `test "$(python3 engine/harness.py version)" = 0.14.0 && python3 -c 'import json; from pathlib import Path; assert json.loads(Path("plugin.json").read_text())["version"] == "0.14.0"' && git --no-pager grep -n -F 0.13.2 main -- engine/harness.py plugin.json` — passed; both working-tree declarations are 0.14.0 and both base declarations are 0.13.2.
- `git --no-pager diff --check` — passed.
- `python3 .harness/harness.py verify --task` — passed all 71 tests on the revised snapshot, and the review gate accepted the evidence.

## Review and disposition

Independent re-review: no blocking findings.

- engine: 0.14.0
- fingerprint: 8d0811e3ab4742852bb7170cdcfbb0818f6ffbab7775b092edb7b975525f8dfe

1. Verified result-first guidance in all 12 skills and four agent prompts; fixed the original direct-invocation gap.
2. Verified the uncertainty and missing-evidence guidance across the same prompts.
3. Verified that direct entry points carry the guidance without configuration and preserve required wording.
4. Verified scrutiny and probe instructions without new blocking or outcome rules.
5. Verified the matching placeholder label and runnable example in the prompt and documentation test.
6. Verified the read-only collision check in the prompt; runtime behavior requires acceptance.
7. Verified the full-brief and no-write instructions, and that multi-brief and generic syntax are unchanged.
8. Verified editable defaults, a fresh check and no silent substitution before normal start.
9. Verified matching version declarations and 71 passing tests; committed version check and live trials follow.

The documentation test checks command shape, not live behavior; the live scenario covers continuation and scrutiny.

## User acceptance

Live sampling of all five roles, including missing reviewer evidence and a mandatory coordinator question, was not run.
Fresh-session direct helper replies, both kinds of missing test coverage, and the applicable but unexercisable probe were added to the UAT scenario and were not run live.
Live plan-only, "not yet", collision, and "open it" trials were not run.
These require an isolated Copilot session with the changed plugin loaded; focused tests check prompt text, command shape, and engine argument compatibility, not Copilot behavior.
Use the new `docs/UAT.md` scenario to exercise runtime behavior; slug availability is local and can change between checks.

## Time and usage
