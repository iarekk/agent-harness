# Handoff

## Changes and evidence

### What changed

- `fingerprint()` stops walking ancestors when it reaches the project root, rather than doing a relative-path calculation for every ancestor.
  On Windows it still checks containment before testing ancestors, because drive syntax and backslashes can change how `pathlib` interprets a Git path.
  It rechecks the directory state for each file and keeps the same symlink refusal, hashed content, and exclusions.
- Version 0.12.1 -> 0.12.2 in `engine/harness.py` and `plugin.json` (patch; no behavior or interface change).

### Verification

- `python3 .harness/harness.py verify --task` ran the configured `python3 -m unittest discover -s tests` check: 60 tests passed in 98.369 s.
- A disposable Git fixture confirmed an edit changes the digest, restoring the original content restores the digest, and a symlinked grandparent triggers the unchanged refusal.
- `git diff --check` and parsing `engine/harness.py` in Python 3.10 syntax mode passed.

### Digest equality and timing (AC 2, 3)

Run from the task worktree with the primary checkout at 362f6bd (0.12.1).
Set `LARGE_PROJECT` to a local clone of Homebrew's `homebrew-cask` tap; the measured checkout had 6,979 tracked files.
Both engines scan the same inputs in one process.
Warm up both engines once, then measure six pairs and alternate which engine goes first.
The script reports each pair and the median for each engine.

```sh
python3 -B - ../../agent-harness/engine/harness.py "$LARGE_PROJECT" <<'PY'
import importlib.util
import sys
import time
from pathlib import Path
from statistics import median

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

old = load('before', sys.argv[1])
new = load('after', 'engine/harness.py')
for root in (Path.cwd(), Path(sys.argv[2]).resolve()):
    for module in (old, new):
        module.fingerprint(root, 'fingerprint-speedup')
    print(root.name)
    pairs = []
    for i in range(6):
        timings = {}
        digests = {}
        for module in ((old, new) if i % 2 == 0 else (new, old)):
            start = time.perf_counter()
            digests[module] = module.fingerprint(root, 'fingerprint-speedup')
            timings[module] = time.perf_counter() - start
        assert digests[old] == digests[new], root
        pairs.append((timings[old], timings[new]))
        print('old first' if i % 2 == 0 else 'new first', *(f'{s:.3f}s' for s in pairs[-1]))
    print('median', *(f'{median(samples):.3f}s' for samples in zip(*pairs)))
PY
```

Observed on Apple M1 with Python 3.15:

| Root | Digests | Before (median) | After (median) |
| --- | --- | --- | --- |
| this repository (worktree) | equal | 0.015 s | 0.013 s |
| homebrew-cask, 6,979 files | equal | 0.484 s | 0.317 s |

That is about 35% less fingerprint time on the large project on this machine, not 35% less total verification time.
All configured checks still run and the timing will vary with the checkout and machine.

### Remaining risks and follow-ups

- The engine does not cache evidence or filesystem state.
- The audit found 15 direct suite runs followed by `verify` (854 seconds combined).
  Propose an ADR-backed task to make coordinator `verify --task` the single authoritative full run by default, keep targeted implementer checks, and rerun the full check when the snapshot changes.
- Separately, test-suite batching belongs in this repository's check configuration, not in the engine or adopter projects.

## Review and disposition

Independent review found no blocking findings or correctness or workflow-contract regressions.
The paired benchmark above addresses the reviewer's concern about ordering bias by alternating which engine runs first.
Windows and Python 3.10 runtime behavior were reviewed by inspection but not run on this machine; the POSIX symlink fixture and Python 3.10 syntax check passed.
Pull request: https://github.com/iarekk/agent-harness/pull/18.

## User acceptance

Passed by the independent acceptance role on the committed implementation.

1. An adopter project reached PR readiness with fresh evidence, rejected stale evidence and premature transitions, ran all checks after a failure, and preserved live output, heartbeat, timeout and process cleanup behavior.
   The symlinked-grandparent case returned the same refusal and exit code as the baseline.
2. All 60 tests passed, and old and new digests matched on both measured checkouts.
3. The acceptance role checked the paired timing method and confirmed the result is scoped to fingerprint time on the test machine.
4. Independent review found no correctness or workflow-contract regression.

Acceptance artifacts are in ignored harness state.

## Time and usage

- Track: small, 4 acceptance criteria
- Elapsed: 9 minutes
- Tokens: about 1,912,000 (approximate)
- Budget: 60 minutes, unlimited tokens
- Overruns: none
