# Handoff

## Changes and evidence

- `engine/harness.py`: `review patch` now passes `--unified=3` to the Git call that writes the patch, so `diff.context` in the user's Git config can no longer produce zero-context (or widened) hunks. Engine `VERSION` 0.12.0 -> 0.12.1; `plugin.json` likewise.
- **Deviation from the brief's wording:** the brief says to add `--unified=3` to `PATCH_FORMAT`. `PATCH_FORMAT` is also passed to the `--raw -z` and `--numstat -z` calls that build the summary, and `-U` implies `--patch` in Git: with it there, those calls also emit the full patch text after the raw/numstat records (checked by hand with Git 2.98). The current parser happens to tolerate this, but it doubles the diff work and makes the summary parsing depend on the patch content. So the option goes only on the patch call, with a comment saying why. The effect on the written patch is the same as the brief intends.
- `tests/test_engine.py`: the hostile-config test also sets `diff.context=0`. New `test_review_patch_keeps_three_lines_of_context_whatever_diff_context_says` sets `diff.context` to `0` and then to `10`, checks that the hunk is `@@ -7,7 +7,7 @@`, and checks that a plain `git apply --index` in a detached worktree at the merge-base reproduces the task worktree's tracked files byte for byte.
- Docs: `docs/ARCHITECTURE.md` lists `--unified=3` among the forced settings; `docs/ADOPTING.md` has a 0.12.1 upgrade note (no migration).

Observed:
- Before the fix (engine 0.12.0 code), the new test failed: the patch held `@@ -10 +10 @@ line 9`, a zero-context hunk. With the fix, all 8 review-patch tests pass. The hostile-config test passed both before and after, because its edits are to one-line files where context makes no difference. The new test is the one that catches the regression.
- `python3 -m unittest discover -s tests`: 60 tests OK on Python 3.15.3.
- `verify --task review-patch-context`: `[test] PASS`.
- `version check --base origin/main`, run in a throwaway clone with these changes committed (the task worktree itself is uncommitted, so there it reports only exempt changes): `Version 0.12.0 -> 0.12.1 (patch) since origin/main`.

Remaining risks:
- Not run on Python 3.10, because no 3.10 interpreter was available. The change adds no new language features, but acceptance criterion 4 is unconfirmed for 3.10.
- The "Prepare a review patch" acceptance scenario and scenario 1 haven't been run by hand. The automated tests cover the same path.

## Review and disposition

Independent review, given the generated review patch: no blocking findings. The deviation (`--unified=3` only on the patch-writing call, because `-U` turns on patch output for the `--raw` and `--numstat` summary calls) was accepted. Fixed after review: `docs/ARCHITECTURE.md` now says the fixed context applies to the patch itself. Acceptance runs the scenarios by hand before `ready`.

## User acceptance

## Time and usage
