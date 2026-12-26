# Agent harness

A workflow for coding with several Copilot CLI agents without making your project depend on a particular application stack.
The planner makes the work testable, the implementer changes the code, a fresh reviewer checks the actual diff, and a separate acceptance role tries the change as a user, following the project's `docs/UAT.md`, before it's marked ready.
Git worktrees isolate concurrent edits.
Your existing tests, not the agents' confidence, determine whether verification passes.

## Try it on one project

You need Git, Python 3.10+, Copilot CLI for the agents, and the project's own toolchain.
Clone this harness separately from your project and install the plugin once:

```sh
copilot plugin marketplace add ~/dev/agent-harness
copilot plugin install harness@agent-harness
```

If you installed an earlier version under the name `agent-harness`, update this checkout, install `harness@agent-harness`, and remove the old entry: `copilot plugin disable agent-harness@agent-harness` for a marketplace install (or delete that key from `enabledPlugins` in `~/.copilot/settings.json`), or `copilot plugin uninstall agent-harness` for a direct install.
Run `/skills reload` in open sessions.
Then, in Copilot at the project root, say **"set up the harness"**.
The `harness:setup` skill adopts or upgrades the harness, changing only what is missing or outdated.
Say **"check the harness setup"** for a report that changes nothing.
The equivalent commands are:

```sh
python3 ~/dev/agent-harness/engine/harness.py doctor    # read-only report; works before adoption
python3 ~/dev/agent-harness/engine/harness.py init --profile elixir
python3 .harness/harness.py verify
copilot
```

Replace `elixir` with `dotnet`, `haskell` (Cabal), `python`, or `generic`.
Omit `--profile` to detect a single stack at the repo root.
Review `harness.json` before running checks and commit the adoption files before branching for a task.
In Copilot, ask: **"Use `/harness` to take this task from a brief through review and acceptance to a pull request."**
Agents commit only to the task branch (locally: the brief when the task starts, the work once review is clean, and the handoff once acceptance is recorded), push or open a PR when you ask, and squash-merge only on request.

## What goes in each repository?

| Layer | Where it lives | How it changes |
| --- | --- | --- |
| Copilot roles and skills | Shared harness checkout, registered as a local marketplace | New Copilot sessions see changes to that checkout. No reinstall or per-session flag. |
| Verification engine | A checked-in `.harness/harness.py` in each project | Deliberate, reviewable upgrade. Verification works without Copilot or access to the shared repository. |
| Checks, architecture, and agent guidance | Each project's `harness.json`, `AGENTS.md`, and `docs/` | Owned by that project. No template re-sync and no inherited language rules. |
| Task briefs and handoffs | `.harness/tasks/<id>/` on the task branch, committed | Reach the pull request and stay in Git history. Public, so no secrets, local paths, or private data. |
| Task status and evidence | `.harness/state/<id>/` in the project's primary checkout, ignored by Git | Local working state shared by every worktree, deleted when the finished task is cleaned up. |

Start with [the first-task guide](docs/CONCEPTS.md), then use [the adoption guide](docs/ADOPTING.md) to start a new project or add the harness to an existing one.
[The workflow](docs/WORKFLOW.md) shows the statuses, roles, your decision points, and what to type for small, medium and large work.
[The reference](docs/REFERENCE.md) lists every command, skill, agent and steering phrase, with a glossary and troubleshooting.
[Architecture](docs/ARCHITECTURE.md) and [decision records](docs/adr/) explain the implementation and trade-offs.

## What the pilots showed

The Elixir pilot used the preset unchanged and ran through the planner, implementer, and independent reviewer in separate Copilot sessions.
The .NET pilot replaced `dotnet test` with `dotnet run --project HarnessPilotDotnet.csproj` to run a dependency-free assertion executable.
Its first failing assertion blocked review; after the fix, verification and independent review passed.
Both used the same engine and task state rules.
The Cabal preset has not been run against a live Haskell project.

## Influences

The [Next.js/Vercel agent environment](https://github.com/piotrberlowski/nextjs-vercel-ai-agent-env) is the primary inspiration for explicit roles, handoffs, verification, and feedback.
[OpenAI's harness engineering write-up](https://openai.com/index/harness-engineering/) informed the short architecture map and the emphasis on executable checks.
[Overalls](https://github.com/ghuntley/overalls) shows what a larger agent platform can become; this project starts with local Git and commands instead of a service.
