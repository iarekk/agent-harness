# Brief

## Goal and scope

A change that alters behavior can't reach `ready` or `in-pr` without a correct one-step version bump, and the same check runs in CI. Engine and plugin version 0.7.0.

In scope:
- `harness.json` `"version"` configuration:
  ```json
  "version": {
    "files": [{"path": "mix.exs", "pattern": "version: \"([^\"]+)\""}],
    "scheme": "semver",
    "exempt": [".harness/**", "harness.json", "AGENTS.md", "docs/**", "*.md"]
  }
  ```
  `files` (required, non-empty): each pattern has exactly one capture group; every file must yield the same version. `scheme`: `semver` (default) or `pvp` (Haskell: `A.B` is the major part). `exempt` (optional) replaces the documented defaults shown above. `"version": false` opts out explicitly. Invalid configuration fails `verify` and `doctor` as a `harness.json` error. Globs use the same matching as the approvals config.
- `version check [--base REF]`: reads each version file at `HEAD` and at the merge-base with the base via `git show`, lists changed non-exempt paths, and exits 1 when: versions disagree or don't parse; non-exempt paths changed without a bump; the bump isn't exactly one step (semver: `1.2.3 → 1.2.4 | 1.3.0 | 2.0.0`; pvp: `A.B.C.D` with the analogous four steps and `A.B` as major; pre-release and build suffixes rejected rather than guessed); or the bump is major without a `major-version` approval line in a `.harness/tasks/*/BRIEF.md` changed in the diff (the format `task approve` writes). Exits 0 with "no bump required" when only exempt paths changed, and prints the old and new versions otherwise. The base defaults to the current task's base resolution (same as the approval gate), so it works from a task worktree, from CI with `--base origin/<branch>`, and with no task.
- The same check gates `ready` and `in-pr` when `version` is configured.
- `doctor` reports `[version]` as configured (with the current version), not configured (advisory), or opted out.
- This repository dogfoods it: `harness.json` lists `engine/harness.py` (`^VERSION = "([^"]+)"$`, multiline) and `plugin.json` (`"version": "([^"]+)"`); CI runs `python3 engine/harness.py version check --base origin/${{ github.base_ref }}` on pull requests (fetching enough history for the merge-base); this change itself bumps 0.6.0 → 0.7.0.
- Roles and skills: the planner proposes the bump level and why in the brief, the user approves it, the reviewer checks the level fits the change; the `harness:verify` or `harness:task` skill explains gate failures; the `harness:start` skill records a `major-version` approval when the user approves a major bump.
- ADR 0007. `ADOPTING.md` gives per-stack examples (Elixir `mix.exs`, .NET `*.csproj`/`Directory.Build.props`, Node `package.json`, Haskell `*.cabal` with `pvp`, Python `pyproject.toml`) and says tag-derived versions should use `"version": false`. `ARCHITECTURE.md` and the managed `AGENTS.md` block mention the gate.

Out of scope: tag-derived versions; writing the bump automatically; changelogs; UAT.

Lifecycle commands for this task run with the primary checkout's engine, since the worktree's `.harness/harness.py` points at the changing engine.

## Acceptance criteria

1. On a branch that changes `src/a` with an unchanged version, `version check` exits 1 and lists `src/a`; `task status ready` refuses with the same message.
2. With only `docs/x.md` or `.harness/tasks/x/BRIEF.md` changed, `version check` exits 0 and says no bump is required.
3. `1.2.3 → 1.2.4`, `→ 1.3.0` pass; `1.2.3 → 1.2.5` and `→ 1.3.1` fail as not a single step.
4. `1.2.3 → 2.0.0` fails until a `.harness/tasks/*/BRIEF.md` in the diff has `- Approved: major-version by …`.
5. With `pvp`, `1.2.3.4 → 1.3.0.0` counts as major and `1.2.3.4 → 1.2.4.0` as minor.
6. Two version files that disagree fail.
7. Invalid `version` config fails `verify` and `doctor`; `"version": false` silences `doctor`'s advisory; no config means no gate.
8. This repository's `harness.json` and CI run the check, this change bumps 0.6.0 → 0.7.0 in both files, and the tests pass.

## Risk and approvals

None.

## Design and rollout

- **The version comes from listed files and a regex, read at both revisions with `git show`.** Why: stdlib-only, fast, stack-agnostic, and needs no toolchain or second checkout for the base. A list covers multi-file setups such as this repository's engine plus `plugin.json`. Rejected: running a project command, which handles computed versions but needs the base built.
- **The planner proposes patch, minor, or major; the user approves it in the brief; the reviewer checks the fit.** The engine enforces only "exactly one step" and the major-version approval, because it can't judge how significant a change is. Rejected: declaring the level in local task state, invisible in the PR.
- **The gate is a status check plus a `version check` command**, computed from Git, so it doesn't touch evidence and runs the same in CI. Rejected: a built-in check inside `verify`, which would run on uncommitted work and tie evidence to base refs.
- **No configuration means no gate**, with a `doctor` advisory that `"version": false` silences. Why: mandatory once configured and visible otherwise, so tag-versioned or unversioned projects aren't blocked.
- **Version 0.7.0** for engine and plugin.
