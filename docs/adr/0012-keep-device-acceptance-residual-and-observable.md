# 0012: Keep device acceptance residual and observable

**Status:** Accepted.
Refines workflow guidance under [0011](0011-scope-acceptance-reruns-with-provenance.md), preserving its provenance and dependency rules and [0009](0009-budgets-and-watchdog.md)'s advisory owner decisions.

**Constraint:** Device execution should prove residual observations, not duplicate named automated tests, consume unbounded inspection output, or hide cost.
Snapshot fingerprints alone cannot establish external runtime identity or starting state.

**Decision:** Require a proof level and evidence source per criterion and an explicit Device gate naming residual observations or None in briefs on both tracks.
Prefer automated UI tests and verified-snapshot artifacts; prohibit unapproved implementer device calls and duplicate acceptance preflights.
Authorized focused device observations report purpose, snapshot/build identity, actions, and observations but do not automatically qualify as acceptance.
Prefer safe disposable emulator snapshots only after checking identity, starting state, prerequisites, and isolation; unknown identity does not justify reuse.

Before every acceptance delegation, estimate device actions and dumps from scenario steps including setup/probes, or explain unknowns, and supply scenario-specific numeric action/dump limits.
Search expected observations without retaining full dumps, allow screenshots only on failure or explicitly approved visual criteria, and batch compatible actions without removing checkpoints or coverage.
Extend the existing handoff summary ledger with planned/actual actions, dumps, artifact counts/references, limits, and overruns with reasons.
Limits remain advisory, with existing owner budget choices and no invented conversion to tokens or time.
Review flags newly duplicated device coverage as non-blocking waste, while retaining blockers for missing criterion support under the approved contract.

**Options and trade-offs:** Always replaying automated behavior on devices was rejected as duplicate execution without additional criterion support.
Universal hard caps and new engine parsing/gates were rejected because scenario costs vary and automatic stops could remove required coverage.
Prompt/template guardrails are backward compatible but need independent review and observed-role rehearsals; static tests alone cannot prove compliance or performance.

**Consequences:** No lifecycle, evidence schema, review binding, fingerprint, dependency closure, historical failure, aggregate `task uat`, isolation, conservative unknown maturity, or owner-only lighter acceptance contract changes.
CI, retry rules, approvals, and merge-head validation remain unchanged.
Existing adopter UAT documents are never overwritten and no state migration is added.
Release engine and plugin together at 0.17.0; live guidance requires merge into the loaded plugin checkout's `main` and `/skills reload`.
The post-reload mobile trial is follow-up validation, not a release prerequisite.
Reported baseline figures of 64 calls, approximately 5M tokens, 57 dumps, and approximately 12 minutes are not independently verified.
Do not claim a 3x improvement without comparable measurements and full criterion support.

**Revisit:** Use the post-reload trial in `docs/UAT.md` to measure calls, approximate tokens, actions, dumps, artifacts, and wall time before considering engine enforcement or performance claims.
