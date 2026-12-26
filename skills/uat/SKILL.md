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
   Give `harness:acceptance` the absolute worktree path, the task id, the brief's absolute path, the project's `docs/UAT.md`, and the absolute artifact folder: the `state` path that `task show` prints, plus `/uat/` (it is in the primary checkout, not the worktree).
   Use a fresh context.
   It runs the scenarios against the acceptance criteria, writes artifacts to that folder, and reports pass, fail, or not run per criterion with the observation or reason.
   Have it attempt one applicable edge or error input per criterion and report the observation or why none applies or can be exercised.
   If subagents aren't available, ask the user to switch with `/agent harness:acceptance`.
   A human may accept instead; note who, what they checked, and the result.
3. **Record it in the handoff.**
   First recheck that the review binding and passing evidence still refer to the snapshot that was tried.
   Under `## User acceptance` in `HANDOFF.md`, write the outcome, each criterion's result and observation, who accepted it (the acceptance role or a named person), and for a skip the reason.
   Include the edge or error probe outcomes and limitations without changing the acceptance decision rules.
   Summarize artifacts; don't paste local paths or private data, since the handoff is public.
4. **Record it in the engine** with `task uat passed`, `task uat failed --reason "<failing criteria>"`, or `task uat skipped --reason "<why>"`.
   It refuses if project files changed since verification, including untracked files created during acceptance; remove them, or return to `in-progress` if a product change is needed.
   Never edit product code or tests to make acceptance pass.
5. **On fail**, run `task status in-progress`, fix the work, and go through verification, review, and acceptance again.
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

Skip with a reason when `docs/UAT.md` has no scenarios that touch the change, or for small PR fixes whose behavior no scenario covers.
For small PR fixes otherwise, rerun only the affected scenarios.
When acceptance shows a user-visible capability with no scenario, suggest adding one to `docs/UAT.md`, and promoting a stable, cheap scenario into an automated check in `harness.json`.
The pull request's Verification section states the acceptance outcome, including a skip and its reason.
