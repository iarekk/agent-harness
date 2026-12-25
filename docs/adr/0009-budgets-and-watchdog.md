# 0009: Watch budgets from the coordinator, and stop only on the user's word

**Status:** Accepted.
Builds on the advisory budgets added in 0.10.0.

**Decision:** The coordinator watches a running task against its time and token budgets from inside the user's Copilot session.
It warns at 80%, asks the user at 100%, and reports suspected stalls, but it never stops an agent or a check without the user's explicit agreement.
The engine stays unaware of the watchdog; its only change is a `## Time and usage` heading at the end of the `HANDOFF.md` stub.

Subagent status, tool-call counts, session token usage, and scheduled prompts exist only inside the Copilot session, and the engine has no Copilot dependency.
The engine keeps reporting `elapsed_seconds`, `over_time`, and `progress`; the `harness` skill does the rest.
An engine daemon or hook was rejected because it needs a background process and breaks the rule of no hooks, external services, or automatic remote actions.

An overrun usually means the estimate was wrong, not the work, and only the user can weigh sunk time against finishing.
At 100% the coordinator asks the running agent to wrap up and offers three choices: extend (`task budget` and a commit of the brief only), let it finish, or stop.
An automatic stop at 100% or after a stall was rejected because it can lose uncommitted work.
Every later watchdog change must keep this rule.

The watchdog wakes every 600 s, every 120 s while a check runs, and never later than the next time threshold.
A ten-minute wake costs little context during long edits, checks are where hangs happen, and the cap keeps warnings on time for short budgets.
A fixed short interval was rejected because it spends tokens on idle wakes.

Stall rules are signals, not verdicts: an unchanged tool-call count across two wakes, a stale `progress` record, or a check quiet for 5 × `heartbeat_seconds` while the 1-minute load is at least the CPU count.
The coordinator reads load with the Python that runs the engine, so no stack-specific command goes into prompts.
Adding load to the engine's `progress` record was rejected as an engine change this decision doesn't need.
A timed-out check is retried at most once by the full-run owner, then reported ([ADR 0010](0010-verify-at-the-coordinator-review-boundary.md)): unlimited retries hide hangs, and no retry escalates noise.

Tokens come from the session store and are always labelled approximate, because usage records may be incomplete or not attributed to one task; without data the coordinator says "unknown" rather than estimating.
Before `ready` the coordinator writes `## Time and usage` in a fixed format, and `harness:start` estimates new budgets from those records (the median per-criterion rate once a track has 3 samples, defaults of 10 and 15 minutes per criterion before then).
An engine `estimate` command was rejected as not needed yet, and free-form notes because they can't be parsed.
`harness:start` always passes both budget flags, so every brief shows whether anyone chose a budget.

The cost is coordinator context spent on wakes, behaviour that depends on Copilot CLI capabilities (background subagents, scheduled prompts, the session store), and a watchdog that only runs while the user's session is open.
Where those capabilities are missing, the implementer runs in the foreground with the same checks at step boundaries and tokens are reported as unknown.
