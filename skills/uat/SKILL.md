---
name: uat
description: Run user acceptance for a task after a clean review, record the outcome, and move it to ready. Use when the review has no blocking findings, or the user says "run acceptance", "UAT", or "try it as a user".
---

You are the coordinator.
In every user-facing reply and handoff, lead with the result, finding, decision, or next action.
Omit greetings, canned thanks or apologies, generic praise, filler narration, and hedges that add no information.
Critique the work, not the person.
Distinguish verified from unverified, failed from not run, and known from approximate or unknown, and state what missing evidence prevents you from concluding.
Keep required questions, confirmations, formats, and content.

Run the engine yourself from the task worktree with `python3 .harness/harness.py`.

**Review binding.**
On entry and before recording acceptance or advancing, apply the full-run recovery check in `harness:verify`.
On every acceptance path, including resume and a human's result, require an applicable disposition with no blockers (or a justified small PR-fix exception) in `HANDOFF.md`.
Read the task's passing `evidence.json` under the `state` path printed by `task show`; the disposition's `engine` and `fingerprint` must both match it.
That match binds the review but doesn't prove verification freshness; the engine gate must also succeed.
If the binding is missing, mismatched, or freshness cannot be established, return to `in-progress` (or stay there) and go through `harness:review` before acceptance.
Do not refresh evidence and advance directly, even if the engine would accept new evidence for the changed snapshot.

1. **Start on the committed snapshot.**
   Commit the reviewed task work to its branch and check the binding on the committed snapshot.
   From `in-review`, run `task status in-uat` to establish a clean tree and current passing evidence.
   Confirm the same binding still matches before delegating; on a change or evidence refusal, reopen through review as above.
   If already `in-uat`, continue testing only if you can establish that the matched snapshot is unchanged since the entry gate; the recorded status is not that proof.
   If acceptance was already recorded, you can use the matched binding and the `task status ready` gate instead of re-entering `in-uat`.
2. **Delegate.**
   Before delegating, apply the scope, cost, and budget decision below, including on reruns.
   Give `harness:acceptance` the absolute worktree path, the task id, the brief's absolute path, the project's `docs/UAT.md`, and the absolute artifact folder: the `state` path that `task show` prints, plus `/uat/` (it is in the primary checkout, not the worktree).
   Supply the agreed execution scope, dependency closure, owner-authored acceptance policy, and any proposed carry-forward ledger with retained artifacts.
   Supply the criterion proof map, approved Device gate, per-scenario action/dump estimates (or explained unknowns), numeric action/dump limits, and runtime identity/reuse plan below.
   Use a fresh context.
   It runs the scenarios against the acceptance criteria, writes artifacts to that folder, and reports pass, fail, or not run per criterion with the observation or reason.
   Have it attempt one applicable edge or error input per criterion and report the observation or why none applies or can be exercised.
   If subagents aren't available, ask the user to switch with `/agent harness:acceptance`.
   A human may accept instead; note who, what they checked, and the result.
3. **Record it in the handoff.**
   First recheck that the review binding and passing evidence still refer to the snapshot that was tried.
   Under `## User acceptance` in `HANDOFF.md`, write the outcome, each criterion's result and observation, who accepted it (the acceptance role or a named person), and for a skip the reason.
   Include the evidence ledger below, distinguishing executed, carried-forward, failed, and not-run results and their limitations.
   Include the edge or error probe outcomes and limitations without changing the acceptance decision rules.
   Summarize artifacts; don't paste local paths or private data, since the handoff is public.
4. **Record it in the engine** with `task uat passed`, `task uat failed --reason "<failing criteria>"`, or `task uat skipped --reason "<why>"`.
   It refuses if project files changed since verification, including untracked files created during acceptance; remove them, or return to `in-progress` if a product change is needed.
   Never edit product code or tests to make acceptance pass.
5. **On fail**, run `task status in-progress`, fix the work, and go through verification, review, and acceptance again.
   Preserve the failed attempt and its provenance; choose the rerun scope under the bounded-fix rules below.
   Bring failures that question the brief to the user.
6. **On pass or skip**, fill in `## Time and usage` in `HANDOFF.md` (format below), commit the handoff (it doesn't make evidence or the acceptance result stale) and run `task status ready`.
   Check the review binding before the transition and treat an evidence or stale acceptance refusal as a reason to reopen through review, not to refresh evidence and advance.

**Time and usage.**
Before `task status ready`, write this section in exactly this format; later budget estimates parse it.
Take elapsed time from `task show` and tokens from the session store as the `harness` skill's watchdog describes.

```
- Track: <small|feature>, <n> acceptance criteria
- Elapsed: <round(elapsed_seconds/60)> minutes
- Tokens: about <N> (approximate)
- Budget: <the brief's Budget line, without "- Budget: ">
- Overruns: none
```

Write `- Tokens: unknown` when usage can't be read, `- Elapsed: unknown` when `elapsed_seconds` is `null`, and list each 100% outcome instead of `none`, separated by `; `, for example `time 120 -> 180 minutes at 121 minutes (extended)`.

## Bounded-fix reruns and evidence ledger

After a bounded fix, establish current passing verification and an applicable independent review disposition (or the existing justified small PR-fix exception) on the corrected committed snapshot before acceptance.
A newly verified fingerprint does not renew an old review or acceptance result.
Record a new aggregate outcome through `task uat`; never relabel an old acceptance record or edit engine evidence, fingerprints, schemas, or lifecycle gates.

Map each criterion to scenarios and steps, including prerequisite setup, runtime state, shared code, and expected observations.
If only a failed acceptance command was corrected and step independence is demonstrated, rerun the failed step and dependent steps, carrying forward only unaffected supported passes.
Otherwise expand to whole affected scenarios or the relevant acceptance suite.
Missing provenance, changed prerequisites or runtime state, changed expectations, or unbounded shared-code impact expands coverage to the affected dependency closure.
When that closure cannot be established, rerun the relevant acceptance suite fully.
Failed, unexecuted, or unsupported steps never become carried-forward passes.
Retain earlier failures as history even when a rerun passes.

Keep a workflow-level ledger in `HANDOFF.md` and detailed logs in ignored acceptance artifacts, not new engine records.
Use one row per criterion/scenario/step with these fields:

| Criterion / scenario / step | Evidence class | Result | Source commit | Source engine / fingerprint | Observation or retained artifact reference | Unaffected rationale or limitation | Planned / actual actions; dumps | Action / dump limits | Artifacts: planned / actual count / references | Overruns / reason |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C1 / S1 / step 1 | executed / carried-forward / failed / not-run | pass / fail / not run | full source SHA | engine version / fingerprint | public-safe observation or artifact label | one-line unaffected rationale for carry-forward; reason for not run | actions 0 / 0; dumps 0 / 0 | 0 / 0 | 0 / 0 / none | none |

Use this one summary ledger for criterion support and device accounting, not separate duplicate reports.
Record purpose and snapshot/build identity in the observation or limitation field for device rows.
Count each device interaction as an action, including a dump request (also counted as a dump); batch tool calls may contain several actions.
Define scenario-specific counting details before execution and count setup/probes and screenshot requests, not only the happy path.
Avoid double-counting shared setup: give it an attributable row and reference it from dependent criteria.
For carried-forward rows, report zero new actions/dumps and label any source counts as historical, not current execution.
Use 0 for no device work and explained unknowns for unavailable measurements, never invented actuals.

Every carried-forward row must identify its source commit, source engine and fingerprint, observation or retained artifact reference, and one-line unaffected rationale explaining why the corrected snapshot leaves it unaffected.
An old engine/fingerprint identifies the source observation, not current task evidence; disclose differences and reject reuse when their impact cannot be bounded.
Validate retained artifacts and the independence rationale against the reviewed diff; a prior `passed` aggregate alone is insufficient.
Aggregate `passed` requires every criterion to be supported by executed or valid carried-forward passes.
Any remaining failure means `failed`; missing coverage is not a pass.
Use the existing skip rules with an explicit reason, never turn not-run coverage into a pass.

## Isolation and lighter acceptance

Run independent scenarios concurrently only when the project documents safe isolation and separate disposable runtimes are available.
Confirm separate ports, databases, data directories, caches, and cleanup ownership, with no shared mutable prerequisites or dependency between concurrent scenarios.
Report attributable results, start/end times and overlapping execution intervals, summed scenario execution durations, and wall time.
A live isolated concurrency check must demonstrate wall time below the summed durations, or be reported as not run with its limitation; concurrency is not a promise of runtime savings.
Otherwise run sequentially and record why.
Do not provision devices or automatically fan out agents.

Read maturity and allowed lighter acceptance only from an owner-authored policy in the project's UAT document.
Agents must not infer or change maturity; only the owner can declare production.
An owner-authorized pre-production policy may permit a single scoped pass, without bypassing criteria, current verification, applicable review, or lifecycle gates.
Unknown maturity or absent authorization uses conservative coverage.
Existing adopters' UAT documents are not overwritten; the starter applies only to new or missing documents.

## Scope, cost, and budget decision

Before every acceptance delegation, map each behavior to named automated tests or document inspection and device-only residuals under the approved brief's explicit Device gate.
None or a missing gate authorizes no device calls; seek owner-approved scope clarification rather than inventing device coverage.
Prefer automated UI tests and verified-snapshot artifacts; do not repeat automated coverage as a device acceptance preflight.
Authorized focused implementer device work reports purpose, snapshot/build identity, actions, and observations but does not automatically qualify as acceptance.
Require current snapshot support and ADR 0011 provenance before reusing observations; unknown identity does not justify reuse.
Prefer safe disposable emulator snapshots after checking snapshot/build identity, starting state, prerequisites, and isolation; otherwise explain the missing evidence and runtime plan.
Do not provision devices.
Estimate device actions and dumps from scenario steps including setup/probes and edge/error cases, or explain unknowns and what would resolve them.
Pass those estimates and scenario-specific numeric action/dump limits to acceptance before execution (0 for no device work); do not invent universal caps or conversions from actions/dumps to tokens or minutes.
Search expected observations instead of retaining full dumps, use screenshots only on failure or for explicitly approved visual criteria, and batch compatible actions without dropping coverage.
Record planned/actual actions, dumps, artifact counts/references, limits, and overruns with reasons in the single summary ledger above.
These limits are advisory: make overruns observable and apply existing owner budget decisions, never silently stop execution or remove coverage.

Before acceptance delegation at the existing 80% time or approximate-token threshold, or whenever estimated acceptance cost exceeds the remaining budget, present the execution scope, estimated cost or unknown, carry-forward rationale, and applicable choices.
Offer the supported targeted rerun, expanded coverage, an owner-authorized lighter pass when applicable, or a user-approved budget extension, let-it-finish, or stop decision under the watchdog policy.
If scope or cost is unknown, state the missing evidence and the conservative coverage required.
Wait for the user's choice when a budget or coverage decision is required; never silently skip coverage, extend budgets, or stop execution.
Without measurable budget usage, report it as unknown and still present scope and cost before delegation.

Skip with a reason when `docs/UAT.md` has no scenarios that touch the change and no applicable scenario can be derived, including small PR fixes whose behavior no scenario covers.
When acceptance shows a user-visible capability with no scenario, suggest adding one to `docs/UAT.md`, and promoting a stable, cheap scenario into an automated check in `harness.json`.
The pull request's Verification section distinguishes executed, carried-forward, failed, and not-run evidence, including skips, reasons, and limitations.
