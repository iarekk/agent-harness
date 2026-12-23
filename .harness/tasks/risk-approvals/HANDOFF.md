# Handoff

## Changes and evidence

**Engine (`engine/harness.py`, 0.6.0)**
- `CATEGORIES` lists the seven high-risk categories. `approval_rules()` validates `harness.json` `approvals` (an object whose keys are known categories and whose values are lists of nonempty glob strings; an empty list is allowed and matches nothing). `checks()` calls it, so bad config fails `verify` (exit 2) and `doctor` (`[config] ... invalid`) as a `harness.json:` error.
- `task new` writes `## Risk and approvals` / `None.` after the acceptance criteria for both tracks; on the feature track it comes before "Design and rollout".
- `task approve <category> --by <name> [--note <text>] [--task <id>]`: rejects unknown categories (exit 2, lists the allowed ones) and a blank `--by`. It rejects `--by` or `--note` when `str.splitlines()` yields more than one line, which covers `\n`, `\r`, `\v`, `\f`, `\x85`, `\u2028`, and the other separators it recognizes. Requires the task branch, then appends `- Approved: <category> by <name> on <YYYY-MM-DD>[: <note>]` at the end of the section, after any earlier approvals. When the section's only nonblank line is `None.`, the first approval replaces it. Creates the section at the end of the brief if it's missing. The brief is split and rewritten on `\n` only, so existing lines keep their bytes, including `\r` and other line-break characters. Only the inserted lines use bare `\n`. Prints a reminder to commit.
- `require_approvals()` runs for `ready` and `in-pr`, after the clean-tree check and before the evidence check. It resolves the base by trying the task's `base`, then `origin/<base>`, then `origin/HEAD`, then `init.defaultBranch`, `main`, and `master` as local branches. A recorded base that doesn't resolve therefore falls back to the default-branch candidates and its merge-base with `HEAD`. The rules are the union, per category, of the `approvals` in `git show <merge-base>:harness.json` (absent, unparsable, or invalid there adds no rules) and in the branch's `harness.json` (invalid there is an error), so a branch can't weaken its own gate. With no rules from either side it does nothing. It runs `git diff --name-only --no-renames` from the merge-base to `HEAD`, skips `.harness/tasks/`, and matches with `fnmatchcase`. Approvals are read only from the `## Risk and approvals` section of `HEAD:.harness/tasks/<id>/BRIEF.md`, split on `\n`. The error names each unapproved category with its paths, e.g. `migrations (db/001.sql, db/nested/002.sql)`. If no base resolves and the branch configures rules, it refuses with a hint to fetch origin or create the base branch locally; if the branch configures none, there is no gate.
- Managed `AGENTS.md` block mentions the categories, `task approve`, and the gate. `plugin.json` is 0.6.0.

**Roles, skills, docs**
- Planner flags categories. The implementer stops on an unflagged category and never runs `task approve`. The reviewer treats unapproved high-risk changes as blocking.
- `harness:start` has a new step 6: get explicit agreement per flagged category, run `task approve` with the user's quoted words, and commit the brief before `in-progress`. `harness:task` covers gate failures and says only the coordinator approves. In `harness:pr`, the Decisions section lists each recorded approval (category, who, note), and approvals also trigger the reviewer's description check. `harness:harness` step 2 and the `CONCEPTS.md` flow, both the Copilot and by-hand versions, mention the approval step.
- New ADR 0006. `ADOPTING.md` has a "Gate high-risk paths" section covering the config, the `fnmatchcase` semantics (`*` matches `/`), and validation. It also recommends CODEOWNERS or required reviewers and says the record is the session's statement, not proof of who approved. `ARCHITECTURE.md` describes the gate. ADR 0006, `ADOPTING.md`, and `ARCHITECTURE.md` describe the base/branch union, the base fallback, and the placeholder replacement. `ADOPTING.md` also states that with no resolvable base and no branch `approvals` there is no gate, and how to keep a base resolvable.

**Tests** (`tests/test_engine.py`, 6 new)
- `test_configured_risky_paths_need_a_committed_approval` (AC 1, 2, 3, 4, 6). An unrelated change reaches `ready`. A `.harness/*` glob doesn't match task documents. `db/001.sql` and `db/nested/002.sql` block `ready` with both names. After `approve` the `None.` placeholder is gone and the brief contains `- Approved: migrations by Jane on <today>`, the uncommitted brief blocks `ready`, and after the commit `ready` and `in-pr` succeed. Approval lines placed under "Acceptance criteria" and under a later "## Notes" heading are committed and ignored, so `ready` still fails. `approve unknown-thing` exits 2 naming the categories. `--by`/`--note` containing `\n`, `\u2028`, `\x85`, `\v`, `\f`, or `\r` exit 2.
- `test_approve_creates_the_section_and_appends_after_earlier_approvals`: covers the missing section, `--note`, `--task`, the non-task branch, placeholder removal when the section sits before "Design and rollout", and that `None.` is kept when the section has other text. A CRLF brief with `\u2028` and `\x85` in a line keeps those bytes exactly after `approve`.
- `test_invalid_base_approvals_config_adds_no_rules`: an invalid `approvals` at the merge-base, fixed on the branch, doesn't block `ready`.
- `test_branch_cannot_weaken_the_base_approvals_config`: the branch deletes `approvals` from `harness.json` and adds `db/001.sql`, and `ready` still fails on `migrations`. A branch-only `auth` rule is added to the base's rule, and `ready` succeeds once both are approved. A mutation check confirmed this test fails when the base rules are dropped.
- `test_unresolvable_recorded_base_falls_back_to_the_default_branch`: a task with `--base gone` is gated against `refs/heads/main`. After `main` is renamed and `init.defaultBranch` points at a missing branch, `ready` refuses with the new hint.
- `test_invalid_approvals_config_fails_verify_and_doctor` (AC 5): string globs, non-string globs, unknown key, and a non-object.
- No-config behavior (AC 3) is also covered by the existing lifecycle tests, which reach `ready`/`in-pr` unchanged.

**Observed results**
- `python3 -m unittest discover -s tests`: 24 tests OK.
- The task was moved `in-review` -> `in-progress` with the primary checkout's engine and left there. `verify --task` run from the worktree with that engine: `[test] PASS`, evidence `passed: true`.
- `doctor` with the new engine in this worktree: `source 0.6.0`, `harness.json: 1 check(s)`.

**Remaining risks**
- Python 3.10 wasn't run locally; only a newer 3.x was available. The new code uses only 3.8-level syntax, and CI runs 3.10.
- A branch can still add rules or approve categories in its own brief; the base config only stops it from removing or narrowing rules. If the task's base can't be resolved and the branch has no `approvals`, there is no gate, even if the base had rules. Server-side review remains the real control.
- If a task records a `base` that exists both locally and as `origin/<base>`, the local branch wins. A stale local base only widens the diff, which is conservative.
- In a CRLF brief, lines inserted by `task approve` use bare `\n`, which mixes line endings. Parsing tolerates this.
- `task approve` works in any task status. The engine doesn't enforce "approve before `in-progress`"; the start skill does.

## Review and disposition

## Review disposition

- Independent review: no blocking findings; all acceptance criteria met.
- Non-blocking, fixed: an unresolvable recorded base falls back to the default branch; approval lines outside the section are tested as ignored; multi-line `--by`/`--note` rejected for every line separator; the PR skill lists recorded approvals; the workflow skill and concepts guide mention the approval step; ADOPTING explains base resolution and the no-gate case.
- Accepted as is: approvals added to a CRLF brief end in `\n`; a branch can still add rules or approve categories in its own brief (visible in the diff and to reviewers).
- Pull request: https://github.com/iarekk/agent-harness/pull/9
