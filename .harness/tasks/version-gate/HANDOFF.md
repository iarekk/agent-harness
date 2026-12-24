# Handoff

## Changes and evidence

**Engine (`engine/harness.py`, 0.7.0)**
- `version_config` validates `harness.json` `"version"`. `files` must be a non-empty list of `{path, pattern}`: a repository-relative path and a regex with exactly one capture group, compiled with `re.MULTILINE`. `scheme` must be `semver` (default) or `pvp`. `exempt` must be a list of globs and replaces the defaults (`.harness/**`, `harness.json`, `AGENTS.md`, `docs/**`, `*.md`). `"version": false` opts out. Unknown keys are rejected. The function is called from `checks()`, so an invalid config fails `verify` and `doctor` as a `harness.json` error.
- Shared with the approvals gate rather than duplicated:
  - `change_base` wraps `approval_base` and the merge-base, and adds an explicit `--base REF`.
  - `changed_paths` is the diff listing.
  - `matches` is the `fnmatchcase` glob test.
  - `approved_categories` parses the approval lines.
  - `require_approvals` now uses these helpers, and its behavior and messages are unchanged.
- `version_gate`:
  - Reads the `version` settings from the committed `harness.json` at `HEAD`, or from the working tree when `harness.json` isn't committed yet, so uncommitted edits can't change the outcome.
  - Lists the paths changed since the merge-base, leaving out `.harness/tasks/` (as the approvals gate does, whatever `exempt` says) and the `exempt` globs. If none remain, it prints "no bump required".
  - Otherwise it reads every file at `HEAD` and at the merge-base with `git show`. At `HEAD` it fails if the files disagree, are unreadable, or have no match.
  - At the merge-base, files that don't exist are left out of the comparison, so adding a version file doesn't block. If none exist there, it passes with "no base version" once `HEAD` has a plain version.
  - It fails if the version is unchanged, listing the paths.
  - It fails on an unparseable version: semver `A.B.C`, pvp `A.B.C.D`, no leading zeros, no pre-release or build suffix.
  - It fails if the bump isn't one of the single-step successors. The message lists the allowed successors.
  - A major step also needs a `major-version` approval line under "Risk and approvals" in a `.harness/tasks/<id>/BRIEF.md` changed in the diff.
  - On success it returns `Version X -> Y (level) since <base>`.
- `version check [--base REF]` exits 1 on a gate failure and 2 on a usage or config error. Without `--base` it uses the current task's base resolution, or the default-branch fallback when there's no task. Plain `version` still prints the engine version.
- `task status ready|in-pr` runs the same gate after the approvals gate and refuses with the same message. With no `version` config there is no gate.
- `doctor` prints a `[version]` line:
  - configured: lists the files, the current working-tree version, and the scheme;
  - not configured: an advisory, not a failure;
  - opted out;
  - invalid, or the files disagree: a failure.
- The managed `AGENTS.md` block mentions the gate.

**Repository**
- `harness.json` lists `engine/harness.py` (`^VERSION = "([^"]+)"$`) and `plugin.json` (`"version": "([^"]+)"`). Its explicit `exempt` is `.harness/**`, `harness.json`, `AGENTS.md`, `docs/**`, `README.md`, without `*.md`, so changes to skills and agents need a bump. Both files are bumped 0.6.0 → 0.7.0.
- CI has a new pull-request-only `version` job. It checks out with `fetch-depth: 0` and runs `python3 engine/harness.py version check --base "origin/$BASE"`, with `BASE` set from `github.base_ref` through `env` rather than written into the script text, to avoid script injection. The required `tests` job now also needs `version` and requires it to succeed on pull requests.
- Docs:
  - New ADR 0007. ADR 0006 now points to it.
  - `ADOPTING.md` covers the config (including that `.harness/tasks/` is always ignored, that version files absent at the base are skipped, and that settings come from the committed `harness.json`), `version check`, a CI snippet, and per-stack examples: Elixir, .NET (`Directory.Build.props` or `*.csproj`), Node, Haskell with `pvp`, Python. It says to use `"version": false` for tag-derived versions, and adds `[version]` to the doctor list.
  - `ARCHITECTURE.md` describes the gate and the CI job.
- Roles and skills:
  - planner: proposes the bump level and why.
  - reviewer: checks the level fits the change.
  - `harness:task`: explains gate failures.
  - `harness:verify`: points to `version check`.
  - `harness:start`: puts the level in the brief and records `major-version` for an approved major bump.
  - `harness:setup`: handles the `[version]` advisory.

**Tests (`tests/test_engine.py`, 10 new)**
- Exempt-only changes need no bump: `docs/x.md`, `.harness/tasks/x/BRIEF.md`, and `README.md`, with and without `--base`.
- `src/a` with an unchanged version exits 1 and lists `src/a`. An uncommitted `"version": false` in the working tree doesn't change that, because the committed config applies. An unresolvable `--base` exits 2.
- semver steps:
  - `1.2.4` and `1.3.0` pass.
  - `1.2.5`, `1.3.1`, and `1.2.2` fail as not a single step.
  - `-rc.1` and `+build` fail as not plain versions.
  - `2.0.0` fails without an approval, with an approval line outside the section, and with a different category, then passes with a proper `major-version` line in a changed brief.
- pvp: `1.2.3.4 → 1.2.4.0` is minor, `→ 1.2.3.5` is patch, `→ 1.3.0.0` and `→ 2.0.0.0` are major (need an approval), `→ 1.3.0.1` isn't a single step, and the 3-part `1.2.4` doesn't parse.
- Two files that disagree fail. A file with no match fails. `doctor` shows the current version and fails when working-tree files disagree.
- `ready` refuses with the same "need a version bump … src/a" message as `version check`. A valid `0.6.0 → 0.7.0` bump reaches `ready`. Then `in-pr` refuses after a commit to `0.8.0` ("not a single step"), and succeeds once it's back at `0.7.0`.
- A version file added on the branch (absent at the merge-base) doesn't block a valid bump of the existing file, but it must agree at `HEAD`.
- With no version file at the merge-base: a missing file at `HEAD` fails, `0.1.0-rc.1` fails, and `0.1.0` passes with the "no base version" note.
- Config validation: 13 invalid shapes each fail `verify`, `doctor`, and `version check`. No config means no gate and a `doctor` advisory, and `false` shows "opted out".
- A custom `exempt` replaces the defaults, and `.harness/tasks/` changes still need no bump under it.

**Observed results** (final run, from this worktree)
- `python3 -m unittest discover -s tests`: 34 tests OK in about 41s.
- `verify --task` with the primary checkout's engine (task moved to `in-progress` first and left there): `[test] PASS`, 34 tests OK in about 41s, evidence recorded as passing. Earlier attempts timed out at the 300s check limit because of heavy machine load from an unrelated application, not because of this change. The unchanged primary checkout slowed down the same way, and the suite runs in about 40s on an idle machine.
- To check the committed result, I committed a snapshot of this working tree in a throwaway temporary clone (deleted afterwards; the task branch has no new commits). There `version check --base main` printed `Version 0.6.0 -> 0.7.0 (minor) since main` (exit 0), with skill and agent changes counted as non-exempt. In an earlier snapshot, changing only `plugin.json` to 0.8.0 failed with "Version files disagree at HEAD" (exit 1).
- In this worktree, where the work is uncommitted, `version check --base main` prints "No version gate configured in harness.json". This is expected: the gate reads the committed `harness.json` at `HEAD`, which doesn't have `version` until this work is committed.
- `doctor` with the new engine: `[version] engine/harness.py, plugin.json: 0.7.0 (semver)`.
- The documented per-stack patterns parse as JSON and match sample files.

**Remaining risks**
- The gate reads `version` from the branch's committed `harness.json`, which is exempt by default. A branch could therefore opt out or widen `exempt` in the same change, unlike approvals, which take the union with the base config. The reviewer has to catch this; ADR 0007 says so.
- Because a version file absent at the merge-base is skipped, deleting every version file at the base and re-adding them would bypass the step check. This is an accepted trade-off so that adopting the gate isn't blocked.
- `pvp` requires exactly four components, as the brief specifies. Haskell packages with three-part versions won't parse.
- `doctor` fails when a configured version file is missing in the working tree, for example while setting up adoption before the file exists.
- `version check` runs only `git show` and `git diff`, but the CI job hasn't run on GitHub yet. Its first real run is this PR.
- Not tested on Python 3.10, which isn't installed here (3.15 was used). The code uses no features newer than 3.10, but this wasn't checked by running it.
- Scope note: the coordinator said to edit only `engine/harness.py`. I read that as "not the `.harness/harness.py` symlink", because the brief's acceptance criteria also require `harness.json`, `plugin.json`, CI, docs, skills, and agents.

## Review and disposition

## Review disposition

- Independent review: no blocking findings; all acceptance criteria met.
- Non-blocking, fixed: this repository's `exempt` no longer exempts skills and agents; version files absent at the merge-base are skipped; `.harness/tasks/` is always ignored; the version configuration is read from the committed `harness.json`; `in-pr` refusal is tested; Observed results reflect the final passing run.
- Accepted as is: a branch can relax its own committed configuration, and removing every version file at the base bypasses the step check; both are visible in the diff and to reviewers.
- Pull request: https://github.com/iarekk/agent-harness/pull/10
