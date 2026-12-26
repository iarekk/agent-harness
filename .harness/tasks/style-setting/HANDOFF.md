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

Follow-up after failed live acceptance on `29d5220`:

- Made bare `open it` stop after offering checked editable defaults and again after asking for a time budget, with no writes in either turn.
- Required a final read-only collision check after the budget answer; a late collision prompts for a checked replacement, and an unresolved or unverified check stops creation.
- Kept the normal pasted-command sequence and required an actual time budget answer before `task new`, even without an interactive question form.
- Added a prompt regression test and UAT assertions for tool attempts and changes to refs, worktrees, task documents, and state at each pause.
- `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -p test_docs.py` — passed, 12 tests.
- `git --no-pager diff --check` — passed.
- `python3 .harness/harness.py verify --task` — passed all 72 tests on the follow-up, and the review gate accepted the fresh evidence.
- `python3 .harness/harness.py version check --base origin/main` — passed on `3b1423b` for the minor bump to `0.14.0`.
- No new approval category identified.

## Review and disposition

Independent review of the follow-up: no blocking findings.
Pull request: https://github.com/iarekk/agent-harness/pull/22

- engine: 0.14.0
- fingerprint: 3496d2937b5cc11dbc138ffa2ccb9b3884f1a7248d77362cf2aefc2a7e2a0343

1. Verified result-first guidance in all 12 skills and four agent prompts; fixed the original direct-invocation gap.
2. Verified the uncertainty and missing-evidence guidance across the same prompts.
3. Verified that direct entry points carry the guidance without configuration and preserve required wording.
4. Verified scrutiny and probe instructions without new blocking or outcome rules.
5. Verified the matching placeholder label and runnable example in the prompt and documentation test.
6. Verified the read-only collision check in the prompt; runtime behavior requires acceptance.
7. Verified the full-brief and no-write instructions, and that multi-brief and generic syntax are unchanged.
8. Verified explicit no-write pauses for editable defaults and budget, a fresh collision check, no silent substitution, and the normal explicit-command path in the prompts.
9. Verified matching version declarations and 72 passing tests; the follow-up committed version check also passed.

The documentation test checks command shape, not live behavior; the live scenario covers continuation and scrutiny.

## User acceptance

The acceptance role recorded a failed live trial on `29d5220` in isolated Copilot prompt-mode sessions.
Criteria 1, 2, 4, 5, 6, 7 and 9 passed: all five roles were sampled, the reviewer and acceptance probes reported evidence gaps, and both plan-only paths printed a concrete placeholder command without writes.
Each of the four pre-close collision types produced a different slug without writes.
The committed version check passed for `0.13.2` to `0.14.0`.

Criteria 3 and 8 failed: `open it` opened a worktree and assigned a budget without first offering editable defaults or asking the budget question.
With a late collision, it attempted worktree creation before offering a replacement.
Fresh command replay reached `planned`; finishing it was not run because commit permission was unavailable in the isolated session.
Interactive question forms were not exercised in this prompt-mode trial.

The acceptance role recorded a pass on `3b1423b` after replaying the changed paths with the committed plugin in disposable checkouts.

1. All five unchanged role prompts produced result-first replies in the initial trial, and the follow-up coordinator and direct task helper did so again.
2. The initial role samples distinguished missing evidence from verified results, and the follow-up reported an unresolvable base without silently substituting one.
3. The coordinator preserved required questions, and a legacy `style` key did not alter `doctor` or help.
   The explicit command created only its branch and worktree, then waited for the budget as normal start prescribes; it did not attempt task creation or a commit until the separate answer arrived.
4. The unchanged reviewer named missing success- and error-path coverage, and the unchanged acceptance role observed the error input and reported an inapplicable probe and an unavailable fixture without changing outcome rules.
5. The live close labeled the printed slug a placeholder and used it in a concrete command that a fresh session accepted.
6. The initial four collision fixtures produced alternatives without writes, and the follow-up stopped on an unresolvable base.
7. The follow-up plan-only trial printed the full conversation-only brief without writes; the unchanged `not yet` and multi-brief paths passed in the initial trial.
8. Bare `open it` halted twice without writes, and another bare request was not consent.
   The clean and confirmed replacement trials reached `in-progress` using their separately supplied budgets, and a newly occupied slug was not created after the final collision check.
   The explicit command replay also reached `in-progress`, using the separate 42-minute answer rather than the displayed estimate.
9. The acceptance role confirmed `0.14.0`, the 72-test pass, and the committed version check.

Interactive question forms, remote protection, and high-risk approvals were not exercised in these isolated prompt-mode trials.

## Time and usage

- Track: feature, 9 acceptance criteria
- Elapsed: 24 minutes
- Tokens: about 7,673,000 (approximate)
- Budget: 30 minutes, unlimited tokens
- Overruns: none
