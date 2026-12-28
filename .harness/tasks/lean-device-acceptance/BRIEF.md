# Brief

## Goal and scope

- Budget: 30 minutes, unlimited tokens

Keep device acceptance justified, nonduplicative, and observable through prompts, generated templates, and guardrails.
Preserve engine lifecycle, schemas, verification, review binding, and ADR 0011 provenance.
Device gate: None.
No mobile application, device provisioning, automation infrastructure, or live performance benchmark is in scope.

## Acceptance criteria

1. Generated briefs on both tracks and planner/start guidance require a proof level (automated test, device-only check, or document inspection) and evidence source per criterion, plus an explicit Device gate naming residual observations or None.
   Proof: automated template regression tests and document inspection; the Budget line stays first.
2. Implementer guidance prohibits device calls without an approved brief device gate and prevents duplicate acceptance preflights.
   Proof: document inspection; authorized focused device work reports purpose, snapshot/build identity, actions, and observations without automatically qualifying as acceptance.
3. The UAT starter maps behavior to named automated tests and device-only residuals, prefers automated UI tests, and requires numeric per-scenario action/dump budgets.
   Proof: automated starter/preservation tests and document inspection; init/upgrade preserve existing adopter documents.
4. Runtime guidance prefers verified-snapshot artifacts and safe disposable emulator snapshots, checking identity, starting state, prerequisites, and isolation.
   Proof: document inspection; unknown identity does not justify reuse.
5. Acceptance searches expected observations, avoids retaining full dumps, uses screenshots only on failure or explicitly approved visual criteria, batches compatible actions, and records planned/actual actions, dumps, artifacts, and overruns in one summary ledger.
   Proof: document inspection and a synthetic ledger rehearsal; budgets do not silently stop execution or remove coverage.
6. Review guidance flags newly duplicated device coverage as non-blocking while retaining blockers for missing criterion support.
   Proof: an independent reviewer rehearsal with a deliberately duplicated device step, distinguishing observed role behavior from static checks.
7. Before acceptance delegation, estimate device actions and dumps from scenario steps including setup/probes, or explain unknowns, and pass estimates/limits to acceptance.
   Proof: document inspection and focused contract tests; existing budget decisions and owner choices remain intact without invented cost conversions.
8. Preserve ADR 0011 review/evidence binding, provenance, dependency closure, historical failures, aggregate task uat, isolation, conservative unknown maturity, and owner-only lighter acceptance.
   Proof: existing regression tests and focused inspection; CI, retry rules, approvals, and merge-head validation remain unchanged.
9. Update workflow/reference/UAT guidance and record the architecture decision, release engine/plugin together at 0.17.0, and document a post-reload mobile trial measuring calls, approximate tokens, actions, dumps, and wall time with full criterion support.
   Proof: documentation/version tests and inspection; the reported 64 calls, approximately 5M tokens, 57 dumps, and approximately 12 minutes are not independently verified, and no 3x improvement is claimed without comparable measurements.

## Risk and approvals

None.

## Design and rollout

Use workflow/template guardrails rather than new engine parsing or gates.
Require scenario-specific numeric limits rather than arbitrary universal caps.
Remove duplicate execution, never criterion support; retain owner-authorized lighter acceptance rules.
Use a minor version bump because this adds backward-compatible workflow capability.
Existing adopter UAT documents are not overwritten.
Skill and agent changes require merging into the loaded plugin checkout's main and /skills reload before live use.
The live mobile performance trial is follow-up validation, not a release prerequisite.
Publishing the ready branch and opening a PR are requested; merging requires separate explicit authorization.
