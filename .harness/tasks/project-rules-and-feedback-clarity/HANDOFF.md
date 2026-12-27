# Handoff

## Changes and evidence

Implemented all six criteria and the UAT documentation follow-up.
Coordinator verification passed and independent review found no blockers.
Pull request: https://github.com/iarekk/agent-harness/pull/23.

- Managed guidance places project-specific rules outside the markers and explains replacement on upgrade.
- Only an absent `AGENTS.md` receives the empty project-rules scaffold and architecture-link comment.
  Existing-file adoption, repeated init, invalid-marker refusal, and byte-preserving upgrade behavior remain intact.
- Doctor warns about replacement of a differing managed block and moving project rules outside first, without writing or changing exit-status semantics.
- Feedback engine behavior remains host-neutral and unchanged.
  The skill specifies checkout-local drafts, sanitized GitHub preview, effective login and host, a fresh explicit approval even in YOLO mode, and an immediate identity recheck.
  Identity or content changes require another preview and approval; failures preserve the draft and do not claim success.
- Workflow and reference explain project-rule ownership, local feedback placement, no automatic ignoring or publishing, and the opt-in submission flow.
- Engine and plugin versions advance together from `0.14.0` to `0.15.0`.
  Engine edits are confined to `engine/harness.py`, not the runner symlink.
- The approved brief and configured checks are unchanged.

Exact check commands below were run from the task worktree.

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests python3 -m unittest -v test_engine.HarnessTest.test_init_preserves_project_data_and_upgrade_only_refreshes_managed_files test_engine.HarnessTest.test_init_scaffolds_project_rules_only_for_an_absent_agents_file test_engine.HarnessTest.test_upgrade_removes_inside_addition_and_preserves_outside_rules_bytes test_engine.HarnessTest.test_init_and_upgrade_refuse_invalid_markers_without_writes test_engine.HarnessTest.test_doctor_warns_on_differing_managed_block_without_writing_or_failing test_engine.HarnessTest.test_feedback_draft_location_listing_and_overwrite_refusal_from_subdirectory test_engine.HarnessTest.test_feedback_drafts_stay_in_the_current_linked_worktree test_engine.HarnessTest.test_doctor_reports_setup_gaps_and_repeated_init_changes_nothing test_engine.HarnessTest.test_upgrade_adds_a_missing_uat_document_and_keeps_an_existing_one test_engine.HarnessTest.test_upgrade_refuses_while_a_task_is_active test_docs
```

Passed: 24 tests in 5.197 seconds, exit 0, no skips.
Coverage includes absent/empty/existing files, mixed line endings, inside-rule removal and outside-rule survival, invalid markers, advisory doctor outcomes, subdirectory and linked-worktree drafts, listing, overwrite refusal, and ordered skill/documentation requirements.

After expanding the upgrade regression to include suffixes without any project-rules section:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests python3 -m unittest -v test_engine.HarnessTest.test_upgrade_removes_inside_addition_and_preserves_outside_rules_bytes
```

Passed: 1 test in 0.492 seconds, exit 0, no skips.

```sh
python3 -c 'import ast, json, pathlib; source = pathlib.Path("engine/harness.py").read_text(); ast.parse(source, feature_version=(3, 10)); version = next(node.value.value for node in ast.parse(source).body if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == "VERSION" for target in node.targets)); assert version == json.loads(pathlib.Path("plugin.json").read_text())["version"] == "0.15.0"; print("Python 3.10 syntax and paired 0.15.0 versions: OK")'
git --no-pager diff --check
git --no-pager diff -- .harness/tasks/project-rules-and-feedback-clarity/BRIEF.md harness.json
```

Passed: Python 3.10 syntax parsing and matching versions, exit 0.
Whitespace check passed, exit 0.
The brief/config diff was empty, exit 0.
Python 3.10 runtime execution was not run; syntax parsing is not a runtime compatibility result.
The configured full suite and `verify --task` were not run, as requested; no task evidence was written.
Full verification attempts by this implementer: 0.

### UAT documentation follow-up

Addressed the coordinator's nonblocking `docs/UAT.md` gap after the reported review found no engine blockers.
The coordinator recorded and committed the user's auth-scope approval in `5f6d703`; this follow-up leaves that approved brief and the configured checks unchanged.
No further engine or skill changes were made.

- Added adopter scenarios for absent-file scaffolding, existing-file preservation, repeated-init idempotence, mixed-line-ending upgrade preservation, inside/outside rules, advisory doctor drift, and invalid markers.
- Added checkout-local and linked-worktree draft scenarios covering listing, overwrite refusal, and absence of automatic ignoring, commits, uploads, or issues.
- Added static and offline no-live-submit consent scenarios for exact sanitized preview, destination/account/host, fresh explicit consent even in YOLO mode, decline/cancellation/ambiguous consent, unavailable authentication, failed recheck, account/content/destination changes, and submission failure.
  The procedure requires interception of every `gh` call with no network or credentials and blocks actual issue execution.
  It explicitly distinguishes static/procedure checks and synthetic URLs from live authenticated success verification.
- Added a focused documentation regression guarding the scenario coverage and no-submit safety boundaries.

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests python3 -m unittest -v test_docs
git --no-pager diff --check
git --no-pager diff -- .harness/tasks/project-rules-and-feedback-clarity/BRIEF.md harness.json
```

Passed: 15 documentation tests in 0.026 seconds, exit 0, no skips.
Whitespace check passed, exit 0; the current approved brief/config diff was empty, exit 0.
Only documentation checks were run for this follow-up, as requested.
Engine regressions were not rerun because engine behavior did not change.
The new adopter scenarios and offline procedure rehearsal were not executed; documentation checks establish coverage wording, not user acceptance or live authenticated behavior.
No full suite, task verification, task evidence, task-status change, commit, or remote submission was performed by this implementer.

## Review and disposition

Independent reviewer: harness:reviewer.
Disposition: no blocking findings; this supersedes the preceding review.
Review binding: engine: 0.15.0; fingerprint: d2d2dd6cdf9224aefbf88f0c321845bc980471e59fa1b5ee2ba787a1688b8506.
The review gate passed before the final patch was captured against base 604e709.
The coordinator's `python3 .harness/harness.py verify --task project-rules-and-feedback-clarity` passed all 81 tests in 97.219 seconds, verifier exit 0.
The preceding snapshot passed 80 tests in 97.975 seconds; neither run timed out or needed a retry.
The user explicitly approved the auth-related scope, recorded in the brief and committed before final review.
Criteria 1–5 were verified against implementation and regressions.
Criterion 6 was verified for local draft behavior and the static skill/documentation contract; executed authenticated submission remained unverified.
The added UAT scenarios address the review's documentation gap.
Static string checks do not prove live sanitization, argument handling, consent compliance, identity changes, cancellation, or remote outcomes.
These evidence limitations are not blocking findings and are retained for acceptance.

Remaining risks: the skill contract is tested statically, not as an executed authenticated submission flow.
Fresh consent and identity comparison depend on skill execution; the host-neutral engine does not enforce remote submission.
Drafts remain non-ignored project files by design and can affect task fingerprints or be staged manually.
Plugin users need an updated plugin checkout and skills reload; adopted projects receive managed guidance through explicit upgrade.

## User acceptance

Outcome: passed, accepted by harness:acceptance on committed snapshot eb287cd.
The review binding and passing evidence remained unchanged before and after acceptance.

1. Passed: generated managed guidance names outside-marker project rules and upgrade preservation.
   Edge: init preserved differing managed guidance and upgrade refreshed it.
2. Passed: absent-file init produced exactly one empty project-rules section and one architecture-link comment.
   Edge: repeated init left all non-Git file bytes unchanged.
3. Passed: empty, unmarked, project-rule, and managed fixtures preserved existing bytes without adding a scaffold.
   Edge: missing, duplicate, and reversed markers each exited 2 without writes.
4. Passed: upgrade removed an inside addition while preserving mixed-LF/CRLF prefix and suffix bytes, including outside rules.
   Edges: repeated upgrade changed nothing; malformed markers exited 2 without writes.
5. Passed: doctor warned about managed replacement and moving rules outside, exited 0 on otherwise healthy adoption, and wrote nothing.
   Edge: a missing UAT document preserved the warning but exited 1 without writes.
6. Passed for local behavior and bounded offline evidence: nested and linked-worktree drafts stayed checkout-local, listing was sorted, overwrite exited 2 with bytes preserved, and HEAD/index/ignore files stayed unchanged.
   Static checks covered exact sanitized preview, account/host/destination, fresh explicit consent even in YOLO mode, identity recheck, preservation, and URL reporting.
   Manual intercepted cases covered rejected or ambiguous consent, unavailable authentication, identity/content/target changes, submission failure, and synthetic success.
   Drafts remained intact; all GitHub calls were intercepted without network, credentials, account switching, or real issue creation.

Acceptance artifacts retain exact commands, exit codes, observations, byte comparisons, and synthetic argument traces in ignored task state.
Thirty CLI checks, 51 static-contract checks, and 24 manual offline cases passed.
Initial acceptance-driver assertion/precondition errors were corrected and their logs retained; they were not product failures.
Disposable repositories were removed and the verified worktree remained clean.
Loaded feedback-skill execution and live authenticated GitHub outcomes were not run and remain unverified.
The manual offline rehearsal and synthetic URL do not prove live submission or runtime skill compliance.

## Time and usage

- Track: feature, 6 acceptance criteria
- Elapsed: 14 minutes
- Tokens: about 7887635 (approximate)
- Budget: 30 minutes, unlimited tokens
- Overruns: none
