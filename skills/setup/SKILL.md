---
name: setup
description: Set up, check, or upgrade the harness in a Git project. Use for "set up the harness", "check the harness setup", "is the harness OK", or "upgrade the harness". Safe to rerun; it changes only what is missing or outdated.
---

You are the coordinator.
In every user-facing reply and handoff, lead with the result, finding, decision, or next action.
Omit greetings, canned thanks or apologies, generic praise, filler narration, and hedges that add no information.
Critique the work, not the person.
Distinguish verified from unverified, failed from not run, and known from approximate or unknown, and state what missing evidence prevents you from concluding.
Keep required questions, confirmations, formats, and content.

Run every command yourself.
This skill is idempotent: on a correctly set up project it reports "nothing to do" and changes nothing.

**1. Find the shared harness checkout.**
It is the source of the `agent-harness` marketplace that provides the `harness` plugin (`copilot plugin marketplace list`); ask the user if you can't find it.
Call its engine `SHARED`, i.e. `python3 <checkout>/engine/harness.py`.

**2. Diagnose.**
From the project's Git root, run `SHARED doctor`.
It never writes.
Each line is `[item] detail: state`; it exits 1 when something is missing or broken.
"outdated" is advisory and doesn't fail.
If `harness.json` is valid, also run `python3 .harness/harness.py verify` for a baseline; it records no task evidence.

**3. Decide the mode from the user's words.**
- *Check* ("check", "is it OK", "status"): report the findings as a short list of problems and advisories, with the fix for each.
  Change nothing.
- *Set up* or *upgrade*: fix only the failing or outdated items, as below.
  Skip everything that is already fine.

**4. Converge.**

| Finding | Action |
| --- | --- |
| Engine, config, records ignore, or docs missing | Run `SHARED init` (add `--profile generic` for a mixed repo). It fills gaps only and never overwrites existing files or the managed block. |
| New or empty `harness.json` | Propose the project's real checks, explaining each command before its first run. |
| Engine or managed `AGENTS.md` block outdated | Run `SHARED upgrade`, but only if `task list` shows no task in `in-progress`, `in-review`, `in-uat`, `ready`, or `in-pr`, because evidence is bound to the engine version. Otherwise report it and defer; `upgrade` itself also refuses and lists active tasks. |
| Obsolete committed `tasks/<id>/` records (`[legacy]`) | Remove them with `git rm -r` as part of the upgrade. Their history stays in Git. |
| Push origin unreachable or no write access | Ask the user to unlock their key (`!ssh-add`) or fix credentials; never change remotes or credentials yourself. |
| `user.email` missing, or not a GitHub no-reply address | Explain that GitHub rejects pushes that expose a private email (GH007) when email privacy is on. With the user's approval, set the no-reply address (`<id>+<login>@users.noreply.github.com`, from `gh api user`) for this repo or globally. |
| `[merge]` squash commit isn't PR title and description | Explain that merge commits then lose the PR's decisions. With the user's approval, run `gh api -X PATCH repos/<owner>/<repo> -f squash_merge_commit_title=PR_TITLE -f squash_merge_commit_message=PR_BODY`. |
| `[merge]` delete branch on merge or auto-merge off | Explain that merged branches pile up on GitHub, and that without auto-merge the session has to wait for checks itself. With approval, `gh api -X PATCH repos/<owner>/<repo> -F delete_branch_on_merge=true -F allow_auto_merge=true`. |
| `[ci]` no required status checks, workflows present | Explain that checks then don't gate merges and auto-merge won't wait for them. Find the check names from a recent default-branch run (`gh api repos/<owner>/<repo>/commits/<sha>/check-runs`). With approval, add a `required_status_checks` rule with those contexts to the default-branch ruleset (`gh api -X PUT repos/<owner>/<repo>/rulesets/<id>`, keeping the existing rules). |
| `[ci]` no required status checks, no workflows | Explain that "checks are green" then means local checks only. Offer to add a CI workflow running the project's checks and require it as above; do it only on request. |
| Check tool missing | Report it; install only if the user asks. |
| `[version]` not configured | Advisory. Ask whether the project should require a version bump per change. If yes, add `version` to `harness.json` with the file and pattern for its stack (see `docs/ADOPTING.md` in the shared repository); if the version comes from tags or the project isn't versioned, set `"version": false`. |
| Default branch `NOT protected` | Explain the risk. With the user's approval, add a ruleset with `gh api`: require a pull request, squash merge only, block force pushes and deletion, no bypass actors. |
| `docs/ARCHITECTURE.md` still the placeholder | Offer to fill in the architecture map from the code. |

**5. Confirm.**
Rerun `SHARED doctor` and `verify`.
Finish with what changed, what was already fine, and anything deferred.
Show the diff.
Make setup and upgrade changes on their own branch from the up-to-date default branch (for example the project's branch pattern with id `harness-upgrade`), never inside a task branch, so feature pull requests contain only feature changes.
Open its pull request when the user asks; never push to a protected default branch.

In the harness source repository itself, run `python3 engine/harness.py doctor`; `init` and `upgrade` don't apply there.
