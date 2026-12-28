# Scope acceptance reruns after bounded fixes

## Goal and scope

- Budget: 30 minutes, unlimited tokens

Reduce repeated acceptance work after bounded fixes while preserving current verification, independent review, and protected merge requirements.
Update coordinator, UAT, acceptance role, PR feedback flow, generated UAT starter, and their documentation and regression tests.
Do not change evidence schemas, fingerprints, lifecycle gates, or existing adopters' UAT documents.
Device provisioning, automatic agent fan-out, and guaranteed runtime savings are out of scope.

## Acceptance criteria

1. After correcting only a failed acceptance command, rerun the failed step and dependent steps, carrying forward unaffected passes after verification and review of the corrected snapshot.
2. Each carried-forward result identifies its criterion/scenario/step, source commit, source engine and fingerprint, observation or retained artifact reference, and one-line unaffected rationale.
Failed, unexecuted, or unsupported steps never become carried-forward passes.
3. Missing provenance, changed prerequisites or runtime state, changed expectations, or unbounded shared-code impact expands coverage to the affected dependency closure.
When the closure cannot be established, rerun the relevant acceptance suite fully.
4. The corrected snapshot requires current passing verification and an applicable independent review disposition before acceptance.
Do not relabel an old acceptance record; record a new aggregate outcome through task uat.
5. Run independent scenarios concurrently only when the project documents safe isolation and separate disposable runtimes are available.
Report attributable results and overlapping execution intervals; otherwise run sequentially and record why.
A live isolated concurrency check should demonstrate wall time below summed scenario execution durations, or report not run with its limitation.
6. The generated UAT starter prompts for user-surface coverage, automated-test references, dependencies, isolation, owner-declared maturity, and allowed lighter acceptance.
An owner-authorized pre-production policy permits a single scoped pass without bypassing criteria or gates.
Unknown maturity uses conservative coverage; existing UAT documents are not overwritten.
7. Before acceptance delegation at the existing 80% threshold or when estimated cost exceeds remaining budget, present scope, estimated cost or unknown, carry-forward rationale, and applicable choices.
Never silently skip coverage, extend budgets, or stop execution.
8. Handoffs and public verification summaries distinguish executed, carried-forward, failed, and not-run evidence with limitations.
Shipping retains required CI, approvals, current-head validation, and protected squash merging.

## Risk and approvals

None.

## Design and rollout

Use a workflow-level evidence ledger in the handoff and ignored artifacts, not new engine records, to preserve engine contracts.
Allow step-level reruns only with demonstrated independence; otherwise expand to whole scenarios or the relevant suite.
Require an owner-authored policy for lighter pre-production acceptance; agents must not infer or change maturity, and only the owner can declare production.
Permit conditional parallelism with documented isolation and available independent runtimes, falling back to sequential execution.
Bump the minor version because this adds backward-compatible workflow capabilities, updating engine and plugin versions together.
Record the durable policy in an ADR consistent with ADRs 0008 and 0010.
Skills and agents take effect after merge and skills reload.
The starter applies only to new or missing UAT documents; no state migration is needed.
