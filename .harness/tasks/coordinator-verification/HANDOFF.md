# Handoff

## Changes and evidence

- Wrote [ADR 0010](../../../docs/adr/0010-verify-at-the-coordinator-review-boundary.md) first, then aligned the implementer, coordinator, and related skill and documentation paths.
- Implementers hand off focused results, including in foreground and agent-switch fallbacks; the coordinator or manual driver owns the full review-boundary run, with explicit opt-in for a standalone implementer.
- Resume uses the intended `task status` transition to reuse a current pass, not `task show` or a handoff claim.
- The full-run owner spends a timeout retry in ignored task state before launch, so interruption, another failure, or a role switch cannot earn a second automatic retry on unchanged inputs.
- The engine and plugin changes are version-only (`0.12.2` to `0.13.0`, a minor workflow change); the brief, runner symlink, check configuration, tests, and CI are unchanged.

Focused command (10 passed in 23.158 seconds):

```sh
PYTHONPATH=tests python3 -B -m unittest -v \
  test_engine.HarnessTest.test_lifecycle_gates_on_fresh_evidence_and_committed_work \
  test_engine.HarnessTest.test_task_commands_default_to_current_task_branch \
  test_engine.HarnessTest.test_failing_rerun_invalidates_old_evidence_even_with_same_inputs \
  test_engine.HarnessTest.test_fingerprint_skips_only_this_tasks_markdown \
  test_engine.HarnessTest.test_acceptance_stage_gates_ready \
  test_engine.HarnessTest.test_acceptance_gates_in_pr \
  test_engine.HarnessTest.test_task_show_reports_progress_and_marks_it_stale_after_verify_dies \
  test_engine.HarnessTest.test_timed_out_check_reports_and_leaves_nothing_running \
  test_engine.HarnessTest.test_version_steps \
  test_engine.HarnessTest.test_version_files_must_agree
```

- The disposable adopter fixtures exercised the engine gates, with missing and failed evidence refused, a document-only commit reusing a pass, source changes invalidating evidence, and changed accepted inputs blocked at `in-pr` even after re-verification.
- The timeout fixture reported the check's elapsed and quiet time and load when available, returned check code 124, and cleaned up the child processes.
- `git diff --check` passed, and `git diff --exit-code HEAD -- .harness/harness.py .harness/tasks/coordinator-verification/BRIEF.md .github harness.json tests` confirmed the out-of-scope files were unchanged.
- A read-only `python3 -B -c` probe checked the configured version patterns against the merge base and working files, confirmed `0.12.2` to `0.13.0` is one minor step, and confirmed the engine and plugin diffs are version-only.
- The static probe also checked changed Markdown for relative links and whitespace and syntax-checked its shell snippets with `sh -n`.
- The implementer did not run the configured suite or write task evidence.
- The coordinator tried `python3 .harness/harness.py task status in-review`, which refused with `Run verify --task coordinator-verification first`.
- The coordinator ran `python3 .harness/harness.py verify --task` once; the configured `python3 -m unittest discover -s tests` passed all 60 tests in 98.563 seconds, and the same transition then succeeded.

Focused check after the review fixes (7 passed in 15.316 seconds):

```sh
PYTHONPATH=tests python3 -B -m unittest -v \
  test_engine.HarnessTest.test_lifecycle_gates_on_fresh_evidence_and_committed_work \
  test_engine.HarnessTest.test_failing_rerun_invalidates_old_evidence_even_with_same_inputs \
  test_engine.HarnessTest.test_acceptance_stage_gates_ready \
  test_engine.HarnessTest.test_acceptance_gates_in_pr \
  test_engine.HarnessTest.test_review_patch_needs_the_task_worktree_and_keeps_evidence_current \
  test_engine.HarnessTest.test_timed_out_check_reports_and_leaves_nothing_running \
  test_engine.HarnessTest.test_sigterm_to_verify_stops_the_check_and_clears_progress
```

- A disposable `HarnessTest` adopter probe created a review patch and handoff disposition for A, changed the inputs to B, and confirmed the raw `in-uat` transition refused stale evidence but accepted independently refreshed B evidence even with A's disposition.
- The probe reopened through `in-progress` and confirmed the `in-review` gate reused B's pass without another run; the new skills require a review for B in that case.
- A second disposable adopter probe pre-recorded the spent marker and interrupted the one retry with SIGTERM; the engine cleared progress without a second timeout or an evidence fingerprint, but the ignored marker survived and the worktree stayed clean.
- `git diff --check` passed, and the runner, brief, test and check configuration, CI, and version-only engine diff were rechecked.
- Relative links, trailing whitespace, and `sh -n` syntax checks passed across the 14 changed Markdown files.
- The implementer did not run the configured suite after the review fixes.
- The coordinator ran `python3 .harness/harness.py verify --task` on the changed snapshot; all 60 tests passed in 102.518 seconds, and `task status in-review` passed.

Focused check after the merge and initial-attempt fixes (5 passed in 13.653 seconds):

```sh
PYTHONPATH=tests python3 -B -m unittest -v \
  test_engine.HarnessTest.test_acceptance_stage_gates_ready \
  test_engine.HarnessTest.test_acceptance_gates_in_pr \
  test_engine.HarnessTest.test_verify_reports_a_running_check_and_forwards_partial_output \
  test_engine.HarnessTest.test_timed_out_check_reports_and_leaves_nothing_running \
  test_engine.HarnessTest.test_sigterm_to_verify_stops_the_check_and_clears_progress
```

- A disposable adopter probe confirmed that review, `uat.json`, and passing evidence agreed at A, but clean B had a different SHA and a fresh pass at B left A's acceptance stale even with status still `in-pr`.
- A second probe saw the first check's timeout and later check's stdout and stderr in live local logs; after stopping the verifier during that later check, the verifier exited 143 with no final check results or fingerprint, but the pending launch note and logs survived and the worktree stayed clean.
- `gh pr merge --help` confirmed the SHA-match flag without contacting GitHub; `git diff --check`, Markdown link and whitespace checks, and `sh -n` passed.
- The engine and plugin still differ from the baseline only by version, and the runner symlink, brief, test and check configuration, and CI are unchanged.
- The implementer did not run the configured suite after these entry-path fixes.
- The coordinator recorded a local launch note and streamed `python3 .harness/harness.py verify --task` into a retained log.
  All 60 tests passed in 100.469 seconds, and the updated snapshot entered `in-review`.
- The recovery and queue-detection edits changed the verified inputs, so the coordinator verified each updated snapshot before re-review.
  The final `python3 .harness/harness.py verify --task` passed all 60 tests in 101.056 seconds.

## Review and disposition

- Prompt paths were inspected for focused handoffs, status-gated reuse, timeout handoffs, and preservation of baseline, CI, and the fresh no-CI PR-head check.
- Review fixes bind the disposition to the engine version and fingerprint captured for the gated review patch (or small PR-fix exception).
- Acceptance checks the binding before using the evidence gate, and if either check fails, it goes back through review rather than accepting a newly verified but unreviewed snapshot.
- The second fix keeps a spent retry pending in ignored task state until the result is known; an interruption or different failure doesn't reopen the automatic retry, and no-CI bookkeeping leaves the PR head clean.
- Merge preflight and the final SHA-matched request both rely on the same clean PR head and the same review, acceptance, and evidence pair; protected CI still applies.
- Each full run now has a pending launch note and observable retained output; an unknown initial attempt can consume the retry even when no final engine result exists.
- Review also confirmed that a pending attempt blocks advancement despite a passing evidence file, and that manual drivers use the same logging policy.
- GitHub's PR-level queue fields cover the base ref without assuming a ruleset is the only way to enable a merge queue.
  The queue-disabled query was exercised; queue-enabled and unavailable-field scenarios remain in the live UAT.
- Independent review found no remaining blockers.
  The disposition applies to `engine: 0.13.0` and `fingerprint: a918887e3ccfa9abcc5ca6cca43cb93b8cb356876b74e66dbb7873992cb2b271`.
- Pull request: https://github.com/iarekk/agent-harness/pull/19.

## User acceptance

Pre-merge acceptance passed by the independent acceptance role.

1. A focused check left no task evidence, and the review gate refused until the full run passed.
   The same pass carried a disposable adopter task through review and acceptance despite a handoff-only commit.
2. Inspection confirmed the same focused handoff for standalone use, with full verification only on explicit request.
3. Source and check-config changes invalidated the previous pass.
   Independently verifying changed inputs left the earlier review and acceptance stale, and the review gate reused the new pass when the task was reopened.
4. Inspection confirmed that PR fixes return through verification and that required CI, approval rules, and the fresh no-CI PR-head check remain in force.
5. A disposable adopter probe confirmed timeout diagnostics, process cleanup, retained output after interrupting a later check, and the value of the durable retry marker when the engine lacked final results or already had passing evidence.
6. The version gate accepted `0.12.2` to `0.13.0`, all 60 tests passed, and the final independent review cleared the acceptance criteria.

The after-merge [live Copilot scenarios](../../../docs/UAT.md#hand-off-focused-checks-and-verify-once) require the installed plugin to be reloaded.
Role-switch behavior, watchdog interaction, and hosted queue, race, and approval variants were not exercised in pre-merge acceptance.

## Time and usage

- Track: feature, 6 acceptance criteria
- Elapsed: 27 minutes
- Tokens: about 13,119,000 (approximate)
- Budget: 90 minutes, unlimited tokens
- Overruns: none
