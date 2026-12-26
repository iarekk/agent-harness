# Adopt and upgrade across projects

Install the shared Copilot plugin once using the [marketplace setup](../README.md#try-it-on-one-project), then run `init` once in each project.
There is no parent Git repository, submodule, or copying of agent prompts.
For example:

```sh
cd ~/dev/my-mix-app
python3 ~/dev/agent-harness/engine/harness.py init --profile elixir
cd ~/dev/my-dotnet-app
python3 ~/dev/agent-harness/engine/harness.py init --profile dotnet
```

Treat profiles as starting points.
Elixir starts with `mix format --check-formatted` and `mix test`.
.NET starts with `dotnet test`; specify a solution or test project so it runs tests, and add lint or build commands when useful.
Haskell starts with `cabal build all` and `cabal test all`; adapt it for Stack if needed.
If a repo contains multiple stacks, use `generic` and add a real check for each part.
Plain `verify` works in CI with the checked-in Python engine; the project installs its toolchain and dependencies.
The harness doesn't generate a CI workflow.

### Start a new project

Install the plugin first, as the [README](../README.md#try-it-on-one-project) describes.
The steps below use the shared checkout at `~/dev/agent-harness`; use yours.
Create the repository and make an initial commit, because `worktree new` needs a commit to branch from.
If Git has no identity on this machine, the commit fails; set one first with `git config --global user.name "Your Name"` and `git config --global user.email you@example.com`.

```sh
mkdir my-app && cd my-app
git init -b main
printf '# My app\n' > README.md
git add README.md && git commit -m "Initial commit"
python3 ~/dev/agent-harness/engine/harness.py init
```

With no stack files at the root, `init` resolves to the `generic` profile and writes `"profile": "generic"` with an empty `checks` list to `harness.json`.
It also writes `.harness/harness.py`, `.harness/.gitignore`, `AGENTS.md`, `docs/ARCHITECTURE.md`, `docs/adr/README.md`, and a starter `docs/UAT.md`.
Without a GitHub remote it warns that `default branch protection could not be confirmed`; set up protection once the repository has one.
Until you add a check, `verify` exits 2 with `harness: harness.json: configure at least one check before verifying`, and `doctor` exits 1 reporting the same.
Add a real check, the command that runs your project's tests, for example:

```json
{
  "schema": 1,
  "profile": "generic",
  "checks": [
    { "name": "test", "argv": ["make", "test"] }
  ]
}
```

Then confirm it passes, check the setup, and commit the adoption files:

```sh
python3 .harness/harness.py verify
python3 .harness/harness.py doctor
git add . && git commit -m "Adopt the harness"
```

`verify` prints `[test] PASS` for a passing check, and `doctor` exits 0 with `[config] harness.json: 1 check(s)`.
Commit before your first task: `worktree new` refuses with `Commit or stash pending changes, or choose an explicit --base` while the adoption files are uncommitted, and in a repository with no commits Git refuses with `fatal: Needed a single revision`.
Then follow [the first-task guide](CONCEPTS.md), or [the workflow](WORKFLOW.md) for what to type.

### Add to an existing project

Install the plugin first, as the [README](../README.md#try-it-on-one-project) describes, or say "set up the harness" in Copilot and let the `harness:setup` skill do these steps.
Start with a read-only report from the project root:

```sh
python3 ~/dev/agent-harness/engine/harness.py doctor
```

`doctor` never writes, works before adoption, and exits 1 listing what is missing, such as `[engine] .harness/harness.py: missing; run init`.
Before adoption its `[config]` line also reports `harness.json: invalid or missing` with a `No such file or directory` detail; that is expected, because `init` creates the file.
It also reports what would fail at pull request time, such as push access and branch protection, so fix those before your first task.
Adopt on its own branch from the up-to-date default branch, so the change gets reviewed like any other:

```sh
git switch -c adopt-harness
python3 ~/dev/agent-harness/engine/harness.py init
```

Without `--profile`, `init` detects a single stack at the root.
When it finds more than one, such as `mix.exs` next to `pyproject.toml`, it exits 2 without writing anything: `harness: Multiple stacks detected; choose --profile explicitly`.
Choose one with `--profile`, usually `generic` for a mixed repository, and add a check for each part:

```sh
python3 ~/dev/agent-harness/engine/harness.py init --profile generic
```

`init` keeps what you already have.
An existing `AGENTS.md` keeps its text, and the harness appends its managed block between the `agent-harness` markers; only that block is ever refreshed.
An existing `docs/ARCHITECTURE.md` or `docs/UAT.md` is left unchanged, and only missing files are added.
Profile checks are starting points: replace them in `harness.json` with the commands your project really runs, such as the test command CI uses, and add lint or build steps when useful.
Once `harness.json` exists, `init` refuses a different `--profile`; edit the checks directly instead.
Then verify, check the setup again, and open a pull request for the adoption:

```sh
python3 .harness/harness.py verify
python3 .harness/harness.py doctor
git add . && git commit -m "Adopt the harness"
```

Review the `AGENTS.md` diff before committing, and fill `docs/ARCHITECTURE.md` with the project's entry points if it was a placeholder.

### Configure checks

`harness.json` contains a `schema` (currently `1`), a descriptive `profile`, and an ordered array of checks.
Each check has a unique `name`, an `argv` array, and an optional `timeout_seconds` (default 300 per check).
Commands run from the project root, without a shell.
Use a checked-in project script for compound work; don't put secrets in command arguments.
Verification refuses an empty list.

While a check runs, `verify` prints a `still running` line to stderr every `heartbeat_seconds` (an optional top-level positive integer, default 30) with the elapsed time, how long the check has printed nothing, and the machine's load, and `task show` reports the running check from another shell.
The engine never stops a check for being quiet; only `timeout_seconds` does, and then it stops everything the check started.
Checks write to pipes rather than a terminal, so some drop colours.
The engine sets `PYTHONUNBUFFERED=1` for checks so Python output appears as it happens; set `PYTHONUNBUFFERED` in your environment to override it.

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

`branch` is optional; it sets the pattern for task branch names and defaults to the literal `iarekk/{id}`, which keeps one owner's task branches distinct in a shared repository.
Other engineers should set their own prefix, such as `alex/{id}` or `feature/{id}`.
To derive the prefix per engineer instead, opt into `{user}/{id}`; `{user}` comes from `git config harness.user`, or from your GitHub login via `gh`.

Only add an automated acceptance check if the project needs it; for version bumps use the gate below.
A passing command is not a substitute for human acceptance of UX or product behavior.

Fill `docs/ARCHITECTURE.md` with entry points, module boundaries, and local setup.
Keep existing project instructions outside the block marked `agent-harness`.
Commit the engine, config, and project guidance.
Keep generated build products ignored, and make any services or data directories distinct per worktree.
Only run checks from a checkout you trust.

### Describe user acceptance

After a clean review each task goes through `in-uat`, where the acceptance role proves the brief's criteria the way a user would ([ADR 0008](adr/0008-accept-the-change-as-a-user-before-ready.md)).
`init` writes a starter `docs/UAT.md` that says there are no scenarios yet, so acceptance is recorded as skipped with a reason until you add some.
Grow it with the product: how to run it as a user, scenarios as given / when / then with exact commands and expected observations, the evidence to capture, and how each worktree gets its own ports and data.
A library runs its examples or doctests, a CLI is invoked with sample inputs, a service is started locally and called, a UI is driven with screenshots and accessibility checks.
Add a scenario when a user-visible capability ships, and promote stable, cheap scenarios into checks in `harness.json`.
The engine never reads this document; it records the outcome with `task uat` and requires a current pass or skip before `ready` and `in-pr`.

### Gate high-risk paths

High-risk categories are `auth` (authentication and authorization), `payments`, `data-deletion`, `secrets`, `migrations`, `production-config`, and `major-version`.
Every brief has a `## Risk and approvals` section.
The planner flags the categories a task touches, the `harness:start` skill asks you to agree to each one and records it with `task approve <category> --by "<name>" --note "<your words>"`, and the reviewer blocks unapproved high-risk changes.
To add an engine backstop, map categories to path globs:

```json
"approvals": {
  "migrations": ["db/migrations/*", "priv/repo/migrations/*"],
  "auth": ["lib/my_app/accounts/*"]
}
```

Globs use Python's `fnmatchcase` against repository-relative paths, so matching is case-sensitive and `*` also matches `/`: `db/*` covers `db/a/b.sql`.
`ready` and `in-pr` then fail, naming the category and paths, until the task's committed `BRIEF.md` has an approval line for every category whose globs match a file the task changed since it left its base.
Task documents under `.harness/tasks/` never match.
The gate applies the union of the rules in the task's base (at the merge-base) and on the branch, so a branch can add rules but removing or narrowing them takes effect only after the change merges; an `approvals` config that is missing or invalid at the base adds nothing.
The base is the task's recorded `base`, else `origin/HEAD`, else the local `init.defaultBranch`, `main`, or `master`; a recorded base that doesn't resolve falls back to the others.
If none resolves, the gate refuses when the branch's `harness.json` has `approvals`, and there is no gate when it has none, even if the base had rules, so keep `origin/HEAD` set (`git remote set-head origin --auto`) or the default branch present locally.
`verify` and `doctor` reject an unknown category or anything but a list of glob strings.
Categories without globs rely on the planner and reviewer.

The approval line is the session's statement of what you agreed to, not proof of who approved: the agent writes the name it was given, and anyone with write access to the branch can edit the brief.
For real assurance, protect the same paths on the server with CODEOWNERS or rulesets that require a review from the right people.

### Gate version bumps

To require a version bump for every change that alters behavior, list where the version lives:

```json
"version": {
  "files": [{"path": "mix.exs", "pattern": "version: \"([^\"]+)\""}],
  "scheme": "semver",
  "exempt": [".harness/**", "harness.json", "AGENTS.md", "docs/**", "*.md"]
}
```

Each `files` entry is a repository-relative `path` and a `pattern` with exactly one capture group; patterns are Python regular expressions compiled with `re.MULTILINE`, so `^` and `$` match at line boundaries, and the first match counts.
Every file must yield the same version.
`scheme` is `semver` (default; `A.B.C`, where `A` is major) or `pvp` (`A.B.C.D`, where `A.B` is the major part).
`exempt` replaces the defaults shown above and uses the same glob matching as `approvals`.
Task documents under `.harness/tasks/` never need a bump, whatever `exempt` says, just as they never match `approvals`.
`verify` and `doctor` reject an invalid `version`.

`python3 .harness/harness.py version check [--base REF]` reads each file at `HEAD` and at the merge-base with the base, and exits 1 when the files disagree or a version doesn't parse; when a non-exempt path changed and the version didn't; when the bump isn't exactly one step (semver `1.2.3` to `1.2.4`, `1.3.0`, or `2.0.0`; pvp `1.2.3.4` to `1.2.3.5`, `1.2.4.0`, `1.3.0.0`, or `2.0.0.0`); or when the step is major and no `.harness/tasks/*/BRIEF.md` changed on the branch has a `- Approved: major-version by ...` line under "Risk and approvals".
Pre-release and build suffixes such as `1.2.4-rc.1` are rejected, not guessed.
If only exempt paths changed it says no bump is required.
A version file that doesn't exist at the merge-base is left out of the comparison, so adding one doesn't block; if none exists there, the check passes with a "no base version" note once the files at `HEAD` agree on a plain version.
The gate reads `version` from the committed `harness.json` at `HEAD` (the working tree's only when it isn't committed yet), so uncommitted edits don't change its outcome.
Without `--base` it uses the same base as the approval gate, so it works from a task worktree or without a task.
`ready` and `in-pr` run the same check.
The brief states the planned level; the engine only enforces a single step and the major approval.

Run it in CI on pull requests with enough history for the merge-base, for example with `actions/checkout` and `fetch-depth: 0`, passing the base branch through an environment variable:

```yaml
- env:
    BASE: ${{ github.base_ref }}
  run: python3 .harness/harness.py version check --base "origin/$BASE"
```

Examples per stack:

| Stack | `files` entries | `scheme` |
| --- | --- | --- |
| Elixir | `{"path": "mix.exs", "pattern": "version: \"([^\"]+)\""}` | `semver` |
| .NET | `{"path": "Directory.Build.props", "pattern": "<Version>([^<]+)</Version>"}`, or the same pattern on each `*.csproj` that sets `<Version>` | `semver` |
| Node | `{"path": "package.json", "pattern": "^  \"version\": \"([^\"]+)\""}` | `semver` |
| Haskell | `{"path": "my-lib.cabal", "pattern": "^version:\\s*(\\S+)$"}` | `pvp` |
| Python | `{"path": "pyproject.toml", "pattern": "^version = \"([^\"]+)\"$"}` | `semver` |

If the version comes from Git tags or is computed at build time, there is no file to read; set `"version": false`.
That also silences `doctor`'s advisory.
Without a `version` key there is no gate, and `doctor` reports it as not configured.

### Protect the default branch

Agents may push task branches and, on request, squash-merge pull requests, so the default branch needs server-side protection.
`init` warns and `doctor` fails when a GitHub default branch is unprotected.
Add a ruleset that requires a pull request, allows only squash merges, blocks force pushes and deletion, and has no bypass actors.
Private repositories need a paid GitHub plan for protection; there, `doctor` reports the check as skipped, and you rely on the agents' policy alone.

### Check before you start

`doctor` never writes.
Besides the setup itself, it checks what otherwise fails at pull request time:

- `[push]`: origin is reachable without prompting and you have write access.
  A locked SSH key fails here; unlock it with `ssh-add`.
- `[identity]`: `user.email` is set.
  It warns when the address isn't a GitHub no-reply one, because GitHub rejects pushes that expose a private email (GH007) when email privacy is on.
- `[merge]`: warns unless squash commits use the PR title and description (`PR_TITLE`/`PR_BODY`), so merge commits keep each change's decisions; and when GitHub doesn't delete merged branches or allow auto-merge.
- `[ci]`: warns when the default branch has no required status checks.
  Without them, "green" means local checks only, or CI that runs but doesn't gate merges, so auto-merge won't wait for it.
- `[records]`: `.harness/.gitignore` ignores `state/`, and no `task.json` or `evidence.json` is tracked under `.harness/`.
  Task status and evidence are local; only `BRIEF.md` and `HANDOFF.md` are committed.
- `[version]`: the version gate's files and current version, `not configured` (advisory), or `opted out`.
- `[legacy]`: task records committed by engine 0.1.0 under `tasks/<id>/`.
  Remove them in the upgrade pull request.

The `harness:start` skill runs `doctor` before opening a task.
When a task's base isn't merged into the default branch, `worktree new` warns, and the skill asks whether to start from the default branch instead, include the base's changes, or stack the pull request.

### Upgrading deliberately

Review the change in the shared repository and choose a revision.
From each project root run `python3 /path/to/reviewed/agent-harness/engine/harness.py upgrade`.
This refreshes only the vendored engine, `.harness/.gitignore`, and the managed instruction block, and adds the starter `docs/UAT.md` if the project has none (an existing one is never changed).
Upgrading from 0.4.0 also moves the local task records under `.harness/tasks/` into the ignored `.harness/state/`; it refuses and lists any task still `in-progress`, `in-review`, `in-uat`, `ready`, or `in-pr`, so finish or abandon those first.
Old briefs aren't moved into Git; move a `planned` task's brief into its worktree's `.harness/tasks/<id>/` by hand, or recreate the task.
Upgrading to 0.10.0 needs no migration: task records written by older engines have no `history` or `budget`, stay valid, and report `"elapsed_seconds": null` in `task show` until their next transition, which starts their history, so active time before the upgrade isn't counted.
Older engines ignore both keys.
Upgrading to 0.11.0 only adds a `## Time and usage` heading to the `HANDOFF.md` stub of new tasks; existing handoffs stay as they are.
Upgrading to 0.11.1 needs no migration: it changes the managed instruction block, so `doctor` reports the block outdated until you run `upgrade`.
From then on `in-pr`, like `ready`, needs a current acceptance result, and `worktree clean` skips any task whose expected worktree path isn't its own worktree on its branch.
Upgrading to 0.12.0 needs no migration and leaves the managed block unchanged: it adds `review patch`, which writes a task's change against its base to `.harness/state/<id>/review.patch` for the reviewer, and the plugin's skills use it whenever the vendored engine has it, falling back to passing the diff with older engines or when the command fails.
It needs Git 2.28 or newer.
Upgrading to 0.12.1 needs no migration: `review patch` now always writes three lines of context, so a patch made with `diff.context` set in the user's Git config still applies with a plain `git apply`.
The plugin's Markdown now has one sentence per line, with the same wording; the managed block and the files `init` writes are unchanged.
Do it on its own branch from the up-to-date default branch, not inside a task branch, so feature pull requests contain only feature changes.
Review the diff, remove any `[legacy]` task records, rerun project checks, and merge it through a pull request.
To roll back, revert that commit.

The local marketplace loads the plugin directly from its checkout.
Update that checkout, then run `/skills reload` or start a new session to pick up the changes.
The engine already vendored into each project stays unchanged until you explicitly upgrade it.
