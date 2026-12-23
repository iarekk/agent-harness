# Adopt and upgrade across projects

Install the shared Copilot plugin once using the [marketplace setup](../README.md#try-it-on-one-project), then run `init` once in each project. There is no parent Git repository, submodule, or copying of agent prompts. For example:

```sh
cd ~/dev/my-mix-app
python3 ~/dev/agent-harness/engine/harness.py init --profile elixir
cd ~/dev/my-dotnet-app
python3 ~/dev/agent-harness/engine/harness.py init --profile dotnet
```

Treat profiles as starting points. Elixir starts with `mix format --check-formatted` and `mix test`. .NET starts with `dotnet test`; specify a solution or test project so it runs tests, and add lint or build commands when useful. Haskell starts with `cabal build all` and `cabal test all`; adapt it for Stack if needed. If a repo contains multiple stacks, use `generic` and add a real check for each part. Plain `verify` works in CI with the checked-in Python engine; the project installs its toolchain and dependencies. The harness doesn't generate a CI workflow.

`harness.json` contains a `schema` (currently `1`), a descriptive `profile`, and an ordered array of checks. Each check has a unique `name`, an `argv` array, and an optional `timeout_seconds` (default 300 per check). Commands run from the project root, without a shell. Use a checked-in project script for compound work; don't put secrets in command arguments. Verification refuses an empty list.

```json
{
  "schema": 1,
  "profile": "dotnet",
  "branch": "iarekk/{id}",
  "checks": [
    { "name": "unit-tests", "argv": ["dotnet", "test", "MyApp.slnx"] },
    { "name": "package-version", "argv": ["python3", "scripts/check_version.py"] }
  ]
}
```

`branch` is optional; it sets the pattern for task branch names and defaults to the literal `iarekk/{id}`, which keeps one owner's task branches distinct in a shared repository. Other engineers should set their own prefix, such as `alex/{id}` or `feature/{id}`. To derive the prefix per engineer instead, opt into `{user}/{id}`; `{user}` comes from `git config harness.user`, or from your GitHub login via `gh`.

Only add a version or automated acceptance check if the project needs it. If acceptance is manual, put the scenario in the brief and the observed result in the handoff. A passing command is not a substitute for human acceptance of UX or product behavior.

Fill `docs/ARCHITECTURE.md` with entry points, module boundaries, and local setup. Keep existing project instructions outside the block marked `agent-harness`. Commit the engine, config, and project guidance. Keep generated build products ignored, and make any services or data directories distinct per worktree. Only run checks from a checkout you trust.

### Gate high-risk paths

High-risk categories are `auth` (authentication and authorization), `payments`, `data-deletion`, `secrets`, `migrations`, `production-config`, and `major-version`. Every brief has a `## Risk and approvals` section. The planner flags the categories a task touches, the `harness:start` skill asks you to agree to each one and records it with `task approve <category> --by "<name>" --note "<your words>"`, and the reviewer blocks unapproved high-risk changes. To add an engine backstop, map categories to path globs:

```json
"approvals": {
  "migrations": ["db/migrations/*", "priv/repo/migrations/*"],
  "auth": ["lib/my_app/accounts/*"]
}
```

Globs use Python's `fnmatchcase` against repository-relative paths, so matching is case-sensitive and `*` also matches `/`: `db/*` covers `db/a/b.sql`. `ready` and `in-pr` then fail, naming the category and paths, until the task's committed `BRIEF.md` has an approval line for every category whose globs match a file the task changed since it left its base. Task documents under `.harness/tasks/` never match. The gate applies the union of the rules in the task's base (at the merge-base) and on the branch, so a branch can add rules but removing or narrowing them takes effect only after the change merges; an `approvals` config that is missing or invalid at the base adds nothing. The base is the task's recorded `base`, else `origin/HEAD`, else the local `init.defaultBranch`, `main`, or `master`; a recorded base that doesn't resolve falls back to the others. If none resolves, the gate refuses when the branch's `harness.json` has `approvals`, and there is no gate when it has none, even if the base had rules, so keep `origin/HEAD` set (`git remote set-head origin --auto`) or the default branch present locally. `verify` and `doctor` reject an unknown category or anything but a list of glob strings. Categories without globs rely on the planner and reviewer.

The approval line is the session's statement of what you agreed to, not proof of who approved: the agent writes the name it was given, and anyone with write access to the branch can edit the brief. For real assurance, protect the same paths on the server with CODEOWNERS or rulesets that require a review from the right people.

### Protect the default branch

Agents may push task branches and, on request, squash-merge pull requests, so the default branch needs server-side protection. `init` warns and `doctor` fails when a GitHub default branch is unprotected. Add a ruleset that requires a pull request, allows only squash merges, blocks force pushes and deletion, and has no bypass actors. Private repositories need a paid GitHub plan for protection; there, `doctor` reports the check as skipped, and you rely on the agents' policy alone.

### Check before you start

`doctor` never writes. Besides the setup itself, it checks what otherwise fails at pull request time:

- `[push]`: origin is reachable without prompting and you have write access. A locked SSH key fails here; unlock it with `ssh-add`.
- `[identity]`: `user.email` is set. It warns when the address isn't a GitHub no-reply one, because GitHub rejects pushes that expose a private email (GH007) when email privacy is on.
- `[merge]`: warns unless squash commits use the PR title and description (`PR_TITLE`/`PR_BODY`), so merge commits keep each change's decisions; and when GitHub doesn't delete merged branches or allow auto-merge.
- `[ci]`: warns when the default branch has no required status checks. Without them, "green" means local checks only, or CI that runs but doesn't gate merges, so auto-merge won't wait for it.
- `[records]`: `.harness/.gitignore` ignores `state/`, and no `task.json` or `evidence.json` is tracked under `.harness/`. Task status and evidence are local; only `BRIEF.md` and `HANDOFF.md` are committed.
- `[legacy]`: task records committed by engine 0.1.0 under `tasks/<id>/`. Remove them in the upgrade pull request.

The `harness:start` skill runs `doctor` before opening a task. When a task's base isn't merged into the default branch, `worktree new` warns, and the skill asks whether to start from the default branch instead, include the base's changes, or stack the pull request.

### Upgrading deliberately

Review the change in the shared repository and choose a revision. From each project root run `python3 /path/to/reviewed/agent-harness/engine/harness.py upgrade`. This refreshes only the vendored engine, `.harness/.gitignore`, and the managed instruction block. Upgrading from 0.4.0 also moves the local task records under `.harness/tasks/` into the ignored `.harness/state/`; it refuses and lists any task still `in-progress`, `in-review`, `ready`, or `in-pr`, so finish or abandon those first. Old briefs aren't moved into Git; move a `planned` task's brief into its worktree's `.harness/tasks/<id>/` by hand, or recreate the task. Do it on its own branch from the up-to-date default branch, not inside a task branch, so feature pull requests contain only feature changes. Review the diff, remove any `[legacy]` task records, rerun project checks, and merge it through a pull request. To roll back, revert that commit.

The local marketplace loads the plugin directly from its checkout. Update that checkout, then run `/skills reload` or start a new session to pick up the changes. The engine already vendored into each project stays unchanged until you explicitly upgrade it.
