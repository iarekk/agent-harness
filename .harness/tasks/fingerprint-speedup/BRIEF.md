# Brief

## Goal and scope

- Budget: 60 minutes, unlimited tokens

Cut the time the engine spends fingerprinting project inputs, which runs twice on every `verify --task` and again at the `in-review`, `ready` and `in-pr` gates, and grows with the number of files in the project.
Profiling `fingerprint()` on a 7,000-file project showed about 73% of its time in the per-file check that no ancestor directory is a symlink, which re-tests every ancestor of every file.

In scope:
- `engine/harness.py`: reduce the overhead of walking ancestors within the project root.
  Keep checking symlinks for each file rather than memoizing directory state, so a directory replaced during a scan isn't hidden by the optimization.
  The fingerprint value, the refusal for a symlinked directory and its message, the hashed content, and the set of skipped paths stay identical.
- Patch version bump 0.12.1 to 0.12.2 in `engine/harness.py` and `plugin.json`, required by this repository's version gate; patch because no behavior or interface changes.

Out of scope, reported as follow-ups instead of worked around:
- Removing the duplicate `verify --task` run between the implementer and the coordinator in `skills/harness/SKILL.md`; it changes the workflow contract and needs an ADR.
- Reducing subprocess fan-out in `tests/test_engine.py`, where the suite's own time is spent.
- Caching results across runs, skipping or parallelizing checks, or changing timeouts.

## Acceptance criteria

1. All configured checks still run with their existing success and failure semantics: `verify` output, exit codes, timeouts, evidence records and freshness gates are unchanged, and a symlinked tracked directory is still refused with the same message.
2. The fingerprint tests and the full suite (`python3 -m unittest discover -s tests`) pass, and the new fingerprint returns the same digest as the old one on this repository and on a large project.
3. The handoff gives before/after timing from comparable runs on the same machine, with the exact commands, and reports the measured improvement without promising machine-independent timing.
4. An independent review finds no correctness or workflow-contract regression.

## Risk and approvals

None.
