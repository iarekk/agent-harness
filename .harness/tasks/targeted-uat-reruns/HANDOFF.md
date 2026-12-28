# Handoff

## Changes and evidence

Implemented workflow-level targeted acceptance reruns and the requested repeatable UAT rehearsal; final focused checks passed, and refreshed verification/review remain coordinator-owned.

- Added bounded-fix dependency closure, provenance ledger, conservative fallback coverage, and new aggregate recording rules to UAT, coordinator, acceptance role, and PR feedback flow.
- Added conditional isolated concurrency, owner-authored pre-production lighter acceptance, and scope/cost choices at the existing 80% threshold or when estimated cost exceeds remaining budget.
- Extended only the generated UAT starter with user surfaces, automated-test references, dependencies, isolation, maturity, and allowed lighter acceptance.
- Updated workflow/reference/architecture documentation and added ADR 0011.
- Bumped engine and plugin together from 0.15.0 to 0.16.0.
- Engine edits are limited to `VERSION` and the UAT starter in `engine/harness.py`; schemas, fingerprints, lifecycle gates, and retry policy are unchanged.
- Added four workflow-contract regressions and one disposable CLI aggregate regression, and strengthened starter preservation coverage, including mixed line endings.
- Added this repository's `docs/UAT.md` bounded-fix rehearsal after the coordinator reported the independent review's missing-scenario finding and explicitly requested it.
  This authorized source-document addition does not change `init` or `upgrade` behavior: existing adopter documents remain preserved byte for byte.
- The rehearsal supplies concrete Alpha/Beta commands and dependency observations, valid reuse and rejected provenance cases, conservative fallback, conditional concurrency with an unavailable-runtime branch, owner-policy decisions, budget choices, and public evidence distinctions.
- Added a focused documentation regression guarding the repeatable scenario and its honest post-merge/reload limitations.

### Exact focused check commands and outcomes

All commands below ran from the assigned task worktree.
Fixture tests create disposable repositories and use their own checks, commits, and transitions; they do not publish source or write this task's evidence.

- `python3 -m unittest discover -s tests -p test_docs.py -v`
  Initial run: failed, 19 tests with four wording-contract assertion failures.
  Second run: failed, 19 tests with one remaining provenance-wording assertion failure.
  Final run after corrections: passed, 19 tests, exit 0.
  Review follow-up run with the new rehearsal regression: passed, 20 tests in 0.030 seconds, exit 0.
- `PYTHONPATH=tests python3 -c 'import unittest; suite=unittest.defaultTestLoader.loadTestsFromName("test_docs"); result=unittest.TestResult(); suite.run(result); print("Tests:", result.testsRun); [(print(str(test), detail.split("AssertionError: ")[-1].split(" not found in ")[0])) for test, detail in result.failures + result.errors]; raise SystemExit(not result.wasSuccessful())'`
  Diagnostic run: failed, exit 1; confirmed the initial four wording mismatches without dumping entire prompts.
- `PYTHONPATH=tests python3 -m unittest -v test_engine.HarnessTest.test_upgrade_adds_a_missing_uat_document_and_keeps_an_existing_one test_engine.HarnessTest.test_bounded_fix_records_new_aggregate_without_extending_engine_schema test_engine.HarnessTest.test_acceptance_stage_gates_ready test_engine.HarnessTest.test_acceptance_gates_in_pr test_engine.HarnessTest.test_skipped_acceptance_allows_ready`
  Both runs passed, five selected tests each, exit 0; final run completed in 13.120 seconds.
- `git --no-pager diff --check`
  Passed on each execution, exit 0, no whitespace errors.
- `git --no-pager diff --stat`
  Passed, exit 0; inspected tracked change scope, with the new untracked ADR inspected separately.
- `git --no-pager diff -- engine/harness.py plugin.json tests/test_engine.py`
  Passed, exit 0; inspected the bounded engine change, paired version bump, and focused fixture coverage.
- `git --no-pager status --short`
  Passed, exit 0; only scoped edits and the new ADR were present before this handoff update.
- `python3 engine/harness.py --version`
  Passed on both executions, exit 0, output `0.16.0`.
- `python3 engine/harness.py task show targeted-uat-reruns`
  Passed, exit 0; read-only context showed `in-progress`, no acceptance or running verification, 179 elapsed seconds, and a 30-minute budget.
  Follow-up execution passed, exit 0; showed the coordinator's review/reopen history, current `in-progress`, no acceptance or running verification, and 520 elapsed seconds.
- `git --no-pager diff --stat -- docs/UAT.md tests/test_docs.py`
  Passed, exit 0; inspected the UAT rehearsal and accumulated focused documentation regression scope.

### Skips and limitations

- Full configured suite and `verify --task targeted-uat-reruns`: not run by this implementer, as requested, including the review follow-up.
  No full task verification attempts or retry allowance were spent by this implementer.
  Coordinator-owned attempt history must be preserved; this handoff does not reset or establish its retry allowance.
- Live isolated acceptance concurrency check: not run.
  The added rehearsal documents conditional independent scenarios, but no live separate disposable acceptance runtimes were supplied or executed.
  Focused test-process overlap is not evidence of scenario runtime savings.
  No wall-time reduction is claimed.
- Live acceptance-agent execution and owner-authorized lighter acceptance: not run.
  Static prompt regressions establish documented requirements, not agent compliance, and no owner-authored maturity authorization was supplied for a live lighter pass.
- The new bounded-fix procedure, interactive budget thresholds, and simulated owner-policy/budget decision cases: documented but not executed.
  Live skill/role selection requires merge into the plugin checkout and `/skills reload`; writing the scenario and passing its static regression do not demonstrate live behavior.
  The unavailable-runtime branch remains explicitly not run, and no post-merge/reload result is claimed.
- Engine regressions were not rerun during this documentation-only follow-up.
  Their earlier five-test passing results remain recorded above; no engine or skill implementation was edited in the follow-up.
- Committed `version check` gate: not run because source remains uncommitted and that gate reads committed snapshots.
  Focused checks confirm engine/plugin equality at 0.16.0; the coordinator must validate the committed version step.
- Python 3.10-specific execution and CI: not run.
  No new dependencies or syntax features were introduced; compatibility remains subject to CI.

## Review and disposition

Independent review of the final patch accepted the documented contract with no blocking findings.
- engine: 0.16.0
- fingerprint: dc727aae6dc511a347c0a9ed5e8ad75e09092a1a564bb3c9d8397bd67201f476
- Criteria 1–3: scoped coverage, provenance and conservative fallback requirements verified statically; live orchestration remains unverified.
- Criterion 4: matching verification/review policy and new aggregate CLI success/error paths verified.
- Criterion 5: conditional isolation, attribution and sequential fallback verified statically; live concurrency not run, no savings claimed.
- Criterion 6: starter fields and byte-preserving adoption verified; live owner authorization not run.
- Criterion 7: scope/cost/choices requirements verified statically; live threshold interaction not run.
- Criterion 8: evidence distinctions and protected shipping contract verified; publication and merge not yet run.
The earlier repeatable-scenario coverage gap was fixed with a bounded-fix rehearsal and regression, then independently reviewed on this new snapshot.
The coordinator's final `python3 .harness/harness.py verify --task` passed 87 tests in 101.297 seconds, verifier exit 0, and the in-review gate passed.
Static wording tests do not prove live agent compliance or external-runtime provenance.

## User acceptance

Not run for this task; no aggregate acceptance outcome was recorded.
Executed evidence consists of the focused documentation tests and disposable CLI regressions above.
Carried-forward task acceptance evidence: none.
Failed evidence consists of the earlier wording-contract checks, subsequently corrected and rerun successfully.
Not-run evidence and its limitations are listed above; missing live execution prevents a claim of runtime savings or demonstrated acceptance-agent behavior.
The workflow ledger remains manually reviewed: the engine intentionally does not establish step independence or external runtime provenance.
Shipping still requires current verification, applicable review, current acceptance, required CI and approvals, current-head validation, and protected squash merging.
Skills and agents take effect only after merge into the plugin checkout and `/skills reload`.

## Time and usage

- Track: feature, 8 acceptance criteria
- Elapsed: 9 minutes
- Tokens: unknown
- Budget: 30 minutes, unlimited tokens
- Overruns: none
