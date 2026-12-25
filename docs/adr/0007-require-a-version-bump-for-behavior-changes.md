# 0007: Require a version bump for behavior changes

**Status:** Accepted.
Builds on [0006](0006-record-approvals-for-high-risk-changes.md).

**Decision:** When `harness.json` configures `version`, a change that touches any path outside the `exempt` globs can't reach `ready` or `in-pr` unless it bumps the project's version by exactly one step, and the same check runs in CI as `version check`.

The version comes from the listed `files`, each read with a regular expression that has one capture group, at `HEAD` and at the merge-base with the base using `git show`.
Every file must yield the same version, so a project with several version sources, such as this repository's engine and `plugin.json`, can't let them drift.
This is stdlib-only, fast, and stack-agnostic, and needs neither a toolchain nor a second checkout of the base.
Running a project command was rejected: it would handle computed versions, but it needs the base built.

The `semver` scheme allows `A.B.C` to step to `A.B.C+1`, `A.B+1.0`, or `A+1.0.0`; `pvp` allows the four analogous steps of `A.B.C.D`, with `A.B` as the major part.
Pre-release and build suffixes are rejected rather than guessed.
The engine can't judge how significant a change is, so it enforces only the single step and, for a major step, a `major-version` approval line (the format `task approve` writes) in a `.harness/tasks/*/BRIEF.md` changed in the diff.
The planner proposes patch, minor, or major and why; the user approves it in the brief; the reviewer checks the level fits.
Declaring the level in local task state was rejected because it would be invisible in the pull request.

The gate is a status check plus a `version check` command, computed from Git, so it doesn't touch task evidence and runs the same locally and in CI.
Without `--base` it uses the approval gate's base resolution, so it works from a task worktree, without a task, and in CI with `--base origin/<branch>`.
A check inside `verify` was rejected because `verify` runs on uncommitted work and would tie evidence to base refs.

Without a `version` key there is no gate, and `doctor` reports it as an advisory; `"version": false` opts out explicitly and silences it.
This keeps the gate mandatory once configured and visible otherwise, without blocking projects whose versions come from tags or that aren't versioned.
The default `exempt` globs cover `.harness/**`, `harness.json`, `AGENTS.md`, `docs/**`, and Markdown files; a project's `exempt` list replaces them, but task documents under `.harness/tasks/` are always ignored, as in the approval gate.
The settings are read from the committed `harness.json` at `HEAD`, so uncommitted edits can't change the result.
A version file absent at the merge-base is left out of the comparison, and with none there the check passes with a note, so adding a version file or adopting the gate isn't blocked by history.
This repository sets `exempt` without `*.md`, because its skills and agents are Markdown that changes behavior.
The config is read from the branch, so a branch could relax its own gate; the reviewer catches changes to it, as with any configuration change.
Tag-derived versions, writing the bump automatically, and changelogs are out of scope.
