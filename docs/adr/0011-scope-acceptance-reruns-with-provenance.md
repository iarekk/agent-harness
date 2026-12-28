# 0011: Scope acceptance reruns with provenance

**Status:** Accepted.
Refines acceptance coverage in [0008](0008-accept-the-change-as-a-user-before-ready.md) while preserving review and verification ownership in [0010](0010-verify-at-the-coordinator-review-boundary.md).

**Decision:** After a bounded fix, acceptance may combine newly executed steps with demonstrated unaffected passes in a workflow-level evidence ledger.
Current passing verification and an applicable independent review disposition (including the existing justified small PR-fix exception) are required on the corrected committed snapshot.
Record a new aggregate outcome through `task uat`, never relabel an old acceptance record.
Evidence schemas, fingerprints, lifecycle gates, and verification retry policy are unchanged.

When only a failed acceptance command is corrected, rerun the failed step and dependent steps if their independence from retained passes is demonstrated.
Each carried-forward criterion/scenario/step identifies its source commit, source engine and fingerprint, observation or retained artifact reference, and one-line unaffected rationale.
Validate those references and rationale against the reviewed diff; an old aggregate pass alone is insufficient.
Failed, unexecuted, or unsupported steps never become carried-forward passes.
Missing provenance, changed prerequisites or runtime state, changed expectations, or unbounded shared-code impact expands coverage to the affected dependency closure.
If that closure cannot be established, rerun the relevant acceptance suite fully.
An aggregate pass requires every criterion supported by executed or valid carried-forward passes.
Retain earlier failures as history and distinguish executed, carried-forward, failed, and not-run evidence with limitations in handoffs and public verification summaries.

Keep the public-safe ledger in `HANDOFF.md` and detailed artifacts in ignored task state.
Adding engine step records or a cache was rejected because dependency independence and external runtime state cannot be established by the file fingerprint.
Always repeating every scenario was rejected for bounded independent fixes, but remains the fallback when impact is uncertain.

Run independent scenarios concurrently only with project-documented safe isolation and available separate disposable runtimes.
Record attributable results, start/end times and overlapping execution intervals, wall time, and summed scenario execution durations.
A live isolated concurrency check must demonstrate wall time below the sum, or be reported as not run with its limitation.
Otherwise run sequentially and say why.
Device provisioning, automatic agent fan-out, and guaranteed runtime savings are out of scope.

Only an owner-authored UAT policy may authorize a single scoped pass for pre-production work, without bypassing criteria, verification, applicable review, or gates.
Agents must not infer or change maturity; only the owner can declare production.
Unknown maturity uses conservative coverage.
New or missing UAT documents receive prompts for user-surface coverage, automated-test references, dependencies, isolation, owner-declared maturity, and allowed lighter acceptance.
Existing adopters' UAT documents are never overwritten; there is no state migration.

Before acceptance delegation at the existing 80% budget threshold or whenever estimated cost exceeds remaining budget, present scope, estimated cost or unknown, carry-forward rationale, and applicable choices.
Choices include supported targeted reruns, expanded coverage, an authorized lighter pass, and explicit budget decisions under the existing watchdog policy.
Never silently skip coverage, extend budgets, or stop execution.
Shipping still requires CI, approvals, current-head validation, and protected squash merging.

**Rollout:** Bump engine and plugin together to 0.16.0 for backward-compatible workflow capabilities.
Skills and agents take effect after merge to the plugin checkout's `main` and `/skills reload`.
The trade-off is a manually reviewed provenance ledger rather than engine-enforced dependency analysis.
