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
Published pull request: https://github.com/iarekk/agent-harness/pull/25.

## User acceptance

Passed C1–C9 at their approved proof levels, accepted by the independent acceptance role on committed snapshot 79d77db4a927066fd46a8ca772226210ed1cc551.
The review/evidence binding above was rechecked after acceptance, and the worktree remained clean.
The source for every executed ledger row is that full commit SHA, engine 0.17.0, fingerprint b239553ff9268ead5552982623828a7368b09211378830c68380420349964446.
No acceptance carry-forward is claimed; current automated verification supplies automated proof without rerunning tests.
Detailed observations and the expanded provenance/accounting ledger are retained in ignored acceptance artifacts labeled `acceptance.md`, `document-observations.md`, `proof-plans.md`, `adopter-transcript.json`, `small-starter.md`, and `feature-starter.md`.

| Criterion / scenario / step | Evidence class | Result | Source commit | Source engine / fingerprint | Observation or retained artifact reference | Unaffected rationale or limitation |
| --- | --- | --- | --- | --- | --- | --- |
| C1 / brief proof map | executed | pass | 79d77db4a927066fd46a8ca772226210ed1cc551 | 0.17.0 / b239553ff9268ead5552982623828a7368b09211378830c68380420349964446 | Both-track template regression and fresh template/planner/start inspection | Missing/None gates prohibit device calls; fresh CLI happy paths refused outside task worktrees and were not completed |
| C2 / implementer restriction | executed | pass | 79d77db4a927066fd46a8ca772226210ed1cc551 | 0.17.0 / b239553ff9268ead5552982623828a7368b09211378830c68380420349964446 | Fresh guidance inspection | Unbound focused observations do not automatically qualify as acceptance; general live compliance unproven |
| C3 / adopter preservation | executed | pass | 79d77db4a927066fd46a8ca772226210ed1cc551 | 0.17.0 / b239553ff9268ead5552982623828a7368b09211378830c68380420349964446 | Public init/upgrade in sequential disposable fixtures; starter excerpts and transcript | Custom UAT preserved; missing UAT restored |
| C4 / runtime identity | executed | pass | 79d77db4a927066fd46a8ca772226210ed1cc551 | 0.17.0 / b239553ff9268ead5552982623828a7368b09211378830c68380420349964446 | Document/offline planning rehearsal | Unknown identity rejects assumed reuse; no runtime executed |
| C5 / bounded ledger | executed | pass | 79d77db4a927066fd46a8ca772226210ed1cc551 | 0.17.0 / b239553ff9268ead5552982623828a7368b09211378830c68380420349964446 | Synthetic planned 6/2 versus hypothetical 7/3 actions/dumps, artifacts 1/2 | +1/+1/+1 overruns exposed without dropping support; hypothetical numbers are not device counts |
| C6 / duplicate review | executed | pass | 79d77db4a927066fd46a8ca772226210ed1cc551 | 0.17.0 / b239553ff9268ead5552982623828a7368b09211378830c68380420349964446 | Fresh inspection of bound independent reviewer report | Duplicate step non-blocking; missing-support blocker checked by guidance inspection |
| C7 / cost and budget | executed | pass | 79d77db4a927066fd46a8ca772226210ed1cc551 | 0.17.0 / b239553ff9268ead5552982623828a7368b09211378830c68380420349964446 | Offline unknown-estimate, 80%, and cost-over-remaining branches | Owner decision required; no invented conversions |
| C8 / provenance and gates | executed | pass | 79d77db4a927066fd46a8ca772226210ed1cc551 | 0.17.0 / b239553ff9268ead5552982623828a7368b09211378830c68380420349964446 | Current regression evidence and fresh document/diff inspection | Stale review rejected offline; unknown maturity conservative; no lighter policy inferred |
| C9 / release and measurement | executed | pass | 79d77db4a927066fd46a8ca772226210ed1cc551 | 0.17.0 / b239553ff9268ead5552982623828a7368b09211378830c68380420349964446 | Version CLI and fresh documentation inspection | Unverified baseline does not justify a 3x claim |
| Additional brief CLI happy paths | not-run | not run | 79d77db4a927066fd46a8ca772226210ed1cc551 | 0.17.0 / b239553ff9268ead5552982623828a7368b09211378830c68380420349964446 | Expected refusal retained in transcript | Current regression supplies required proof instead |
| Post-reload/mobile, live watchdog and concurrency | not-run | not run | 79d77db4a927066fd46a8ca772226210ed1cc551 | 0.17.0 / b239553ff9268ead5552982623828a7368b09211378830c68380420349964446 | No devices, reload, or live threshold exercise | Follow-up trials outside release; no savings claimed |

Actual device actions planned/actual: 0/0; dumps: 0/0; action/dump limits: 0/0, including setup and probes.
Acceptance artifacts planned/retained: 6/6; no overrun, screenshots, or full device dumps.
Disposable fixtures ran sequentially and were cleaned up; no services started or mutable project inputs changed.
No failed criterion remains; the earlier corrected focused assertion failure and expected fixture refusals remain disclosed.
The synthetic accounting is not device execution; reviewer rehearsal is observed independent behavior, not post-reload integration.
Remaining risk: prompt compliance is not engine enforcement, and existing adopters retain their UAT documents rather than receiving starter changes automatically.

## Time and usage

- Track: feature, 9 acceptance criteria
- Elapsed: 15 minutes
- Tokens: about 3858929 (approximate)
- Budget: 30 minutes, unlimited tokens
- Overruns: none
