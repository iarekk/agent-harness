# Handoff

## Changes and evidence

Implemented the scoped prompt/template guardrails and bumped engine/plugin version declarations together to 0.17.0; 35 focused tests pass.
No device calls, benchmark, task evidence generation, status changes, approvals, commits, pushes, or PR actions were performed.

- Generated briefs on both tracks now request criterion proof levels/evidence sources and an explicit residual-observation Device gate, with Budget still first.
- Planner/start, implementer, reviewer, coordinator, and acceptance guidance distinguish automated/document proof from device-only residuals, prohibit unapproved device calls and duplicate preflights, and retain missing-support blockers.
- The UAT starter adds behavior/test mapping, numeric per-scenario action/dump planning and limits, validated artifact/runtime reuse, selective observations, conditional screenshots, and a single accounting/provenance ledger.
- The ledger includes planned/actual actions, dumps, artifact counts/references, limits, and explained overruns; setup/probes count and limits remain advisory.
- Workflow/reference/UAT guidance and ADR 0012 document the decision, trade-offs, reload requirement, independent reviewer rehearsal, and separately authorized follow-up mobile measurement.
- Engine changes are confined to `engine/harness.py` version/template text; the runner symlink, approved brief, and `harness.json` are unchanged.
- No engine parsing, lifecycle, evidence schema, review binding, provenance, dependency closure, historical-failure, aggregate acceptance, isolation, maturity, owner authorization, CI, retry, approval, or merge-head rules were changed.

### Focused checks

Commands below ran from the assigned task worktree; the machine-specific `cd` prefix is omitted from this public handoff.

```sh
PYTHONPATH=tests python3 -m unittest test_docs
```

Passed twice: 23 tests each, exit 0.
The final run took 0.044 seconds.
This covers static prompt/document contracts, version agreement, and the synthetic ledger arithmetic, not live role compliance.

```sh
PYTHONPATH=tests python3 -m unittest test_engine.HarnessTest.test_brief_templates_require_proof_and_device_gate_on_both_tracks test_engine.HarnessTest.test_upgrade_adds_a_missing_uat_document_and_keeps_an_existing_one test_engine.HarnessTest.test_bounded_fix_records_new_aggregate_without_extending_engine_schema test_engine.HarnessTest.test_acceptance_stage_gates_ready test_engine.HarnessTest.test_skipped_acceptance_allows_ready test_engine.HarnessTest.test_acceptance_gates_in_pr test_engine.HarnessTest.test_task_new_records_budget_and_history test_engine.HarnessTest.test_task_budget_rewrites_the_record_and_the_brief_line test_engine.HarnessTest.test_budgets_never_block_and_budget_edits_keep_evidence_current test_engine.HarnessTest.test_review_patch_needs_the_task_worktree_and_keeps_evidence_current test_engine.HarnessTest.test_version_steps test_engine.HarnessTest.test_version_files_must_agree
```

Initial run: 12 tests, 11 passed and one failed, exit 1, 24.941 seconds.
The existing budget/history test assumed the Acceptance criteria heading immediately followed Budget; its assertion was updated to include the new Device gate while preserving Budget-first coverage.
Final rerun: all 12 passed, exit 0, 24.749 seconds.
Integration fixtures operate on disposable repositories; any fixture verification records are not evidence for this task.

```sh
git --no-pager diff --check
git --no-pager diff -- .harness/tasks/lean-device-acceptance/BRIEF.md harness.json
test -L .harness/harness.py
```

Passed, exit 0: no whitespace errors, no diff for the approved brief/check configuration, and the runner remains a symlink.

### Coverage and limitations

- C1/C3: automated regressions cover both generated brief tracks, Budget-first ordering, UAT starter additions, missing-document upgrade, and byte-preservation of existing adopter UAT documents across init/upgrade.
- C2/C4/C7: static contract checks and document inspection support implementer restrictions, runtime identity checks, predelegation estimates/limits, and unchanged owner budget decisions; actual agent behavior is not established.
- C5: synthetic ledger rehearsal checks planned actions/dumps 6/2, hypothetical actual 7/3, planned/actual artifacts 1/2, and explicit +1/+1/+1 overruns.
  Its rows remain explicitly synthetic and not-run, not device observations or criterion passes.
- C6: reviewer instructions and a repeatable coordinator-owned live duplicate-step rehearsal are present; independent observed-role rehearsal is not run.
- C8: focused existing regressions pass for aggregate/schema preservation, lifecycle gates, budgets, review-patch evidence stability, and version rules; the full configured suite was not run.
- C9: docs/version checks pass and ADR 0012 follows the ADR skill conventions.
  Reloaded guidance and the separately approved mobile trial are not run.
  The reported 64 calls, approximately 5M tokens, 57 dumps, and approximately 12 minutes remain independently unverified; no 3x improvement is claimed.

## Review and disposition

Independent reviewer: no blocking findings; C1–C9 verified at their specified proof levels against the complete review patch based on origin/main at ab634d0.
- engine: 0.17.0
- fingerprint: b239553ff9268ead5552982623828a7368b09211378830c68380420349964446

The coordinator ran `python3 .harness/harness.py verify --task lean-device-acceptance`: all 91 tests passed in 110.669 seconds, verifier exit 0.
The initial full verification passed; no timeout or retry occurred.
The review gate passed before the evidence pair was captured and the patch generated; no project inputs changed afterward.
The independent reviewer read the captured full-verification log without rerunning tests.

The C6 independent synthetic role rehearsal produced the required non-blocking finding: an emulator step repeating the passing `test_date_bounds` rejection without a residual UI observation duplicates automated coverage.
The reviewer recommended removing that device step and referencing the test instead, while retaining a blocker for genuinely missing criterion support.
This is observed reviewer behavior on a synthetic proposal, not a product finding, device execution, or post-reload integration.
Static prompt checks do not prove live agent compliance; the synthetic ledger validates accounting rather than real device interactions.
No high-risk changes or owner decisions were identified.

## User acceptance

Not run by the implementer, as assigned.
The synthetic rehearsal is arithmetic/document inspection only, not live reviewer behavior or mobile acceptance.
The post-reload mobile performance trial requires separate owner-approved scope and is follow-up validation, not a release prerequisite.
Remaining risk: prompt guardrails depend on agent compliance, and existing adopters keep their own UAT documents unchanged rather than receiving these starter additions automatically.

## Time and usage

- Task elapsed: unknown in this handoff; coordinator should read task state before finalizing acceptance.
- Tokens: unknown.
- Budget: 30 minutes, unlimited tokens.
- Overruns: none observed during this focused implementation; task-level accounting remains coordinator-owned.
