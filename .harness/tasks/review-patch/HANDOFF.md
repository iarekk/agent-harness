# Handoff

## Changes and evidence

What changed:

- **Engine** (`engine/harness.py`, 0.11.1 -> 0.12.0): new `review patch [--task <id>] [--base <ref>] [--include <path>]... [--binary]`.
  - Task resolution: `--task` defaults to the current task branch. A run on another branch is refused through `require_task_branch`.
  - Base: comes from `change_base`; an explicit `--base` wins. When no base resolves, it exits 2 and names `--base`.
  - Staging: copies the worktree's index (keeping its mtime, see below) into a temporary directory outside the repository; without an index it starts from `read-tree HEAD`. Under `GIT_INDEX_FILE` it runs `add -u` and adds the `--include` paths as literal pathspecs, then diffs the merge-base against that index.
  - Object store: new blobs go to a temporary `GIT_OBJECT_DIRECTORY`, with the real object store as an alternate. That way the command adds no loose objects to the Git directory (criterion 6).
  - Git config: `core.fsmonitor`, `core.splitIndex` and `core.untrackedCache` are switched off for these calls.
  - Portable output: `--no-ext-diff --no-textconv --no-color --no-renames --no-relative --submodule=short --src-prefix=a/ --dst-prefix=b/`, plus `--binary --full-index` with `--binary`.
  - `--include` checks: refuses a missing path, an ignored path (checked with `check-ignore --stdin -z`, so it's literal), a path outside the repository (including through a symlinked parent directory), and `.git`. It checks all of these before touching anything, so no patch is written or replaced.
  - Output: writes `.harness/state/<id>/review.patch` in the primary checkout atomically. It prints the path, `Base: <name> (<short merge-base>)`, one status line per file (`(mode a -> b)` for mode changes, `(binary)` for binary files), `Size: <bytes> bytes, <lines> lines`, the `--binary` hint when needed, and `Untracked, not included:` (one indented path per line, or `none`). With an empty patch it prints `No changes against <name>`.
  - The `git()` helper gained an optional `env` argument. `GUIDANCE`, `init`, `doctor`, gates and transitions are unchanged.
- **Racy-clean bug found and fixed during testing:** copying the index with a new mtime defeated Git's racy-clean detection, so a file rewritten at the same size within the same timestamp could be left out. The copy now keeps the index's mtime (`shutil.copy2`). A deterministic regression test covers this; it fails with the old copy.
- **Skills and agent:**
  - `skills/review`: run `review patch` with `--include`, resolve every not-included file, pass the path plus the patch inline when it's at most 50 KB, and say the patch is the change under review.
  - `skills/harness` step 4 and `skills/pr` step 4: create the patch before the reviewer runs.
  - All three skills fall back to the old procedure when `review patch --help` fails or the command itself fails.
  - Over 50 KB, the skills pass the per-file summary from the command's output instead of the inline patch.
  - `agents/reviewer`: treats a supplied patch as the change under review, reports files it couldn't see in full, and still asks for the patch or diff when none is supplied.
- **Docs:** a `review patch` paragraph in `docs/ARCHITECTURE.md`, a 0.12.0 note in `docs/ADOPTING.md`, and a new `docs/UAT.md` scenario "Prepare a review patch".
- **Tests:** 7 new tests in `tests/test_engine.py`:
  - whole change and an untouched repository under hostile diff config, with a replay that matches byte for byte including executable bits;
  - binary marking and replay with `--binary`;
  - base selection and refusals that keep the previous patch;
  - `--include` from a subdirectory;
  - starting from `HEAD` without a worktree index;
  - task resolution and evidence staying current;
  - the racy-clean regression.

  The `cli` helper gained an `env` option. A mutation check confirmed that the untouched-repository test fails if the temporary object directory is removed.

Observed results:

- `python3 -m unittest discover -s tests`: 57 tests OK on Python 3.15.3 with Git 2.98.0.
- `verify --task review-patch` (primary engine 0.11.1): `[test] PASS`; evidence recorded.
- `version check`: the working tree isn't committed yet, so I checked it in a throwaway clone at the merge-base with this branch's own review patch applied and committed. It reported `Version 0.11.1 -> 0.12.0 (minor) since origin/main`. The applied tree matched the worktree exactly (only the ignored `__pycache__` differed).
- UAT scenario 1 and "Prepare a review patch" were run by hand in a throwaway project and gave the documented results. Running them is what caught the missing `HANDOFF.md` line in the scenario text, which is now fixed.

Remaining risks:

- **Python 3.10 not run locally:** only 3.15 was available, so 3.10 relies on CI. The new code avoids newer syntax; for example, it has no backslashes inside f-string expressions.
- **Git version:** `--no-relative` needs Git 2.28 or later. Older Git fails the command with Git's own error (exit 2); the skills then fall back to the diff, and it never blocks a transition.
- **Skills and agent unchecked in use:** they were checked by reading only. They take effect after merge and `/skills reload`, and should be confirmed on the first review here.
- **Renames:** `--no-renames` shows a renamed file as a deletion plus an addition, which is larger but deterministic and matches `changed_paths`.
- **Clean/smudge filters (for example LFS or `autocrlf`):** the patch carries the cleaned (index) form of each file.

## Review and disposition

Independent review: no blocking findings. Non-blocking findings and their disposition:

1. **Fallback when the command itself fails:** fixed. `skills/review`, `skills/harness` step 4 and `skills/pr` step 4 now fall back to the old procedure when `review patch --help` fails or when `review patch` itself fails (for example on Git older than 2.28). The Git 2.28 requirement is now stated in `docs/ARCHITECTURE.md` and `docs/ADOPTING.md`.
2. **Overstated "object store untouched":** fixed. `docs/ARCHITECTURE.md` now says no object is added to the repository, but Git may refresh the mtimes of existing objects and clean filters such as Git LFS may write to their own stores. It also mentions the `.git` refusal, literal `--include` paths relative to the current directory, and the forced diff and config settings (including the rename behaviour).
3. **Missing worktree index:** fixed. Without an index the temporary index now starts from `read-tree HEAD` rather than empty, so committed files aren't reported as deleted. A new test covers it and fails without the fix; the missing index stays missing afterwards.
4. **Test gaps:** fixed. A new test covers `--include` from a subdirectory (`x.txt` and `../top.txt`). The no-base refusal test now checks the previous patch stays byte-identical.
5. **Large patches and the brief path:** fixed. For patches over 50 KB, `skills/review` (and the harness and PR steps) pass the per-file status lines and size from the command's output along with the path, and always pass the brief's absolute path in the worktree.

Accepted without change: a run killed by SIGKILL can leave its temporary directory in the system temp folder. The brief requires cleanup on success and on error only, and both are done and tested.

After the fixes: `python3 -m unittest discover -s tests` passed with 59 tests. With the primary engine (0.11.1), the task went `in-review -> in-progress` and `verify --task review-patch` passed (`[test] PASS`, exit 0). A focused re-review of the fixes, given a fresh patch from this command, confirmed all five with no new findings.

## User acceptance

Passed, against the committed change in a throwaway project with the branch engine (0.12.0). Scenario 1 (adopt and take a task through the lifecycle) passed as a regression. The new "Prepare a review patch" scenario passed: `review patch --include new.txt` printed the patch path, `Base: refs/heads/main (<short commit>)`, the six expected status lines, the size, and only `stray.txt` under `Untracked, not included:`; `git status --porcelain` didn't change; `--include missing.txt` exited 2 and left the patch as it was; and the patch applied cleanly to a worktree at the merge-base. The skills, the reviewer agent and the unchanged `GUIDANCE` were checked by reading. This task's own reviews already used the command: the reviewer received the generated patch and reported it made the review clearly easier. The skills take full effect after merge and `/skills reload`.

## Time and usage

- Track: feature, 12 acceptance criteria
- Elapsed: 23 minutes
- Tokens: about 7,618,000 (approximate)
- Budget: 180 minutes, unlimited tokens
- Overruns: none

Pull request: https://github.com/iarekk/agent-harness/pull/16
