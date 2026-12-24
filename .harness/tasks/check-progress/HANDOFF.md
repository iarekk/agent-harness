# Handoff

## Changes and evidence

Changes (uncommitted, for the coordinator to commit):

- `engine/harness.py` (0.8.0 -> 0.9.0) and `plugin.json` (0.9.0).
  - New `run_check`: `Popen` with `start_new_session` where `os.setsid`/`os.killpg` exist. Two daemon reader threads forward stdout and stderr with `os.read` chunks, so partial lines appear at once, and record when the check last printed. Every `heartbeat_seconds` it prints `[name] still running: Ns elapsed, quiet Ns, load X on N CPUs` to stderr (no load part without `os.getloadavg`).
  - On timeout it sends SIGTERM to the group, waits 2 s, then sends SIGKILL to the group. It reports `timed out after Ts: elapsed, quiet, load`, and the check's code stays 124. Where there are no process groups it falls back to `terminate`/`kill` on the child alone. Any exception during the wait, including the first progress write, Ctrl-C, and the SIGTERM/SIGHUP handling below, also stops the group. Reader joins are limited to 1 s so a leftover process can't hang `verify`.
  - Checks run with `PYTHONUNBUFFERED=1` (via `env.setdefault`, so an existing value wins). This decision was added to the brief's "Design and rollout" after review, with coordinator approval.
  - Readers keep draining a check's pipes, dropping the output, if writing to `verify`'s own stdout or stderr fails (`OSError` including `BrokenPipeError`, or `ValueError`), so the check never blocks on a full pipe.
  - `verify` installs SIGTERM and SIGHUP handlers (where they exist) that raise `SystemExit(128 + signum)` and ignore repeat signals. That goes through the existing exception path, which stops the check's group. The previous handlers are restored afterwards.
  - `heartbeat_seconds`: optional top-level key, a positive int (bools rejected), default 30. It is checked inside `checks()`, so `verify` and `doctor` both report it.
  - `verify --task` writes `progress` (`check`, `heartbeat_seconds`, `started`, `last_output` (null until the check prints), and `last_progress`, all UTC ISO-8601) to `evidence.json` when each check starts and at each heartbeat. A `finally` removes `progress` when the run ends, including after errors, Ctrl-C, SIGTERM, or SIGHUP. `passed` and `fingerprint` handling are unchanged.
  - `task show` adds `progress` (or null) with `stale: true` when `last_progress` is more than 3 x `heartbeat_seconds` old. The interval is stored in the record, so `task show` doesn't depend on the current config.
- `tests/test_engine.py`: 5 new tests (about 11 s total, heartbeat 1):
  - AC1 and AC4: heartbeat lines, plus a `.` forwarded while the check is still running (5 s window).
  - AC2: `task show` progress while the check runs, then stale after `verify` is force-killed. The sleep check's group is cleaned up even if the test fails.
  - AC3: timeout message with load, `FAIL (124)`, and the grandchild `sleep` gone afterwards. It also checks that an unflushed `print` is forwarded before the timeout (`PYTHONUNBUFFERED`).
  - SIGTERM to `verify`: exit 143, the check and its grandchild are gone, `progress` is removed from `evidence.json`, and `task show` reports `progress: null`.
  - AC5: 0, -1, 1.5, "30", and true are rejected by `verify` and `doctor`.
- Docs: `docs/ARCHITECTURE.md` (new paragraph on check execution, progress, `PYTHONUNBUFFERED`, and signal handling), `docs/ADOPTING.md` (the `heartbeat_seconds` key and the `PYTHONUNBUFFERED` default), `docs/UAT.md` (new scenario "Watch a slow or hung check").

Observed results:

- After the review fixes: `python3 -m unittest discover -s tests` ran 42 tests, OK (about 58 s) on Python 3.15.
- Following the coordinator's instructions, I moved the task from `in-review` to `in-progress` with the primary checkout's 0.8.0 engine, then ran `verify --task` with that engine: `[test] PASS`, exit 0. The task is left in `in-progress`. The evidence was recorded with engine 0.8.0, so the 0.9.0 engine will treat it as stale. Rerun `verify --task` with the branch engine after commit if a transition needs it.
- Broken-pipe probe: `verify | head -c 20` with a check that prints 200,000 lines. The check still finished, in about 0.35 s, so it didn't block. `verify` then exited 2 with `harness: Broken pipe` when its own status line failed.
- `version check` in the worktree reports only exempt paths, because the changes are uncommitted and it compares `HEAD`. In a throwaway clone with the diff committed, it reports `Version 0.8.0 -> 0.9.0 (minor)`.
- I ran the UAT hang command by hand: `timed out after 1s: 1s elapsed, quiet 1s, load 2.5 on 8 CPUs`, `FAIL (124)`, and `ps` found no leftover `sleep`.
- Not run: Python 3.10, because no 3.10 interpreter was available on this machine. The code avoids features newer than 3.10, but that is unverified (AC6 is partly open).

Remaining risks:

- Checks now write to pipes, so some tools drop colours. Non-Python tools that block-buffer piped output can still look quiet; `PYTHONUNBUFFERED` only affects Python.
- Because the check runs in its own session, a terminal's Ctrl-C reaches only `verify`, which stops the check's group. SIGTERM and SIGHUP are handled the same way. Only SIGKILL to `verify` leaves the check running, and then its progress record goes stale as designed.
- `verify` changes the SIGTERM/SIGHUP handlers only for the duration of the checks, and only in the main thread, which is always the case from the CLI.
- A process that a passing check leaves behind is not stopped. Only its pipes are abandoned after 1 s.
- The heartbeat and the check's own stderr can share one line when the check last printed a partial line.

## Review and disposition

Independent review: no blocking findings. Fixed after review:

- `verify` now handles SIGTERM and SIGHUP, so closing the terminal or a terminate signal stops the check's process group instead of orphaning it.
- The first progress report moved inside the guarded section, and the progress record is always removed when `verify` ends.
- Reader threads keep draining a check's output if `verify`'s own output is closed, so the check never blocks.
- Checks run with `PYTHONUNBUFFERED=1` unless set, so Python output isn't held back and quiet time isn't overstated. Recorded in the brief.
- Tests: wider timing window, cleanup of the slow check even on failure, and a SIGTERM test.

Accepted as is: Python 3.10 compatibility is checked by CI rather than locally.

## User acceptance

Ran the branch engine against a throwaway project, as an adopter would. *Adopt and lifecycle*: pass. *Watch a slow or hung check*: pass. The slow check's `.` appeared at once, `verify` printed `[slow] still running: …s elapsed, quiet …s, load … on 8 CPUs` lines and `[slow] PASS`, and `task show` during the run reported `progress` with `"check": "slow"` and `"stale": false`. The hung check printed `[hang] timed out after 1s: 1s elapsed, quiet 1s, load …`, then `[hang] FAIL (124)`, and its background `sleep` was gone. `heartbeat_seconds: 0` and non-integers made `verify` exit 2 and `doctor` exit 1. After `verify --task` was force-stopped, `task show` reported `"stale": true`. *Upgrade an older adoption*: pass. `version check` reports `0.8.0 -> 0.9.0 (minor)`. Tests passed on Python 3.15; Python 3.10 is covered by the required CI matrix.

Pull request: https://github.com/iarekk/agent-harness/pull/12
