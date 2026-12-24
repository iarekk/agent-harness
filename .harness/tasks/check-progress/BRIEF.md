# Brief

## Goal and scope

A check that runs long or prints nothing becomes visible within one interval, both in `verify`'s output and through `task show`, and a timed-out check leaves nothing running. Engine and plugin version 0.9.0 (minor).

In scope:
- Run each check with `Popen` in its own process group, forwarding its stdout and stderr through reader threads (unbuffered, so partial lines such as test dots appear immediately) and tracking when it last printed.
- Every `heartbeat_seconds` (new optional top-level `harness.json` key, positive integer, default 30) while a check runs, print to stderr a line like `[test] still running: 120s elapsed, quiet 95s, load 14.2 on 8 CPUs`. Load comes from `os.getloadavg()` and is omitted where unavailable.
- During `verify --task`, record progress in `evidence.json`: the running check's name, start time, last output time, and last progress time (UTC ISO-8601). Progress doesn't affect whether evidence counts as fresh or passing.
- `task show` reports that progress, marked stale when the last progress time is older than three intervals (for example, `verify` was killed).
- On timeout, stop the whole process group, then report elapsed time, quiet time, and load in the error. The exit code stays 124.
- Tests, `docs/ARCHITECTURE.md`, `docs/ADOPTING.md` (the new key), and a `docs/UAT.md` scenario.

Out of scope: stopping a check for printing nothing; retries; budgets; anything about agents.

## Acceptance criteria

1. A check running `python3 -c "import time; time.sleep(3)"` with `heartbeat_seconds: 1` prints at least two `still running` lines and passes.
2. While it runs, `task show` from another shell shows the progress record with the check's name; after a killed `verify`, the record is reported as stale.
3. A check that times out prints elapsed time, quiet time, and load (where available), exits 124, and leaves no child process behind (tested with a grandchild `sleep`).
4. A check that prints `.` without a newline has it forwarded before the check ends.
5. `heartbeat_seconds: 0` or a non-integer is a `harness.json` error in `verify` and `doctor`.
6. Existing tests pass on 3.10 and 3.x; `version check` reports `0.8.0 -> 0.9.0 (minor)`.

## Risk and approvals

None.

## Design and rollout

- **Checks print through the engine.** Why: quiet time and partial output become visible; silence was the symptom when checks timed out unnoticed. Cost: checks no longer see a terminal, so some lose colours. Rejected: printing straight to the terminal, which can only report elapsed time.
- **The engine doesn't stop a check for being quiet.** Why: some checks are quiet for minutes by design, and a starved machine looks like a hang; the engine reports quiet time and load and leaves the decision to the coordinator. Rejected: an optional idle timeout, for now.
- **Progress lives in `evidence.json`**, which only `verify` writes. Rejected: a separate progress file.
- **Version 0.9.0** for engine and plugin.
- **Checks run with `PYTHONUNBUFFERED=1`** unless the environment already sets it (added after review; approved by the coordinator). Why: piped Python output is block-buffered, which overstated quiet time and lost output on timeout. Users can override it by setting the variable themselves.
