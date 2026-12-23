# Agent harness

A workflow for coding with several Copilot CLI agents without making your project depend on a particular application stack. The planner makes the work testable, the implementer changes the code, and a fresh reviewer checks the actual diff. Git worktrees isolate concurrent edits. Your existing tests, not the agents' confidence, determine whether verification passes.

## Try it on one project

You need Git, Python 3.9+, Copilot CLI for the agents, and the project's own toolchain. Clone this harness separately from your project. From the project root:

```sh
python3 ~/dev/agent-harness/engine/harness.py init --profile elixir
python3 .harness/harness.py doctor
python3 .harness/harness.py verify
copilot --plugin-dir ~/dev/agent-harness
```

Replace `elixir` with `dotnet`, `haskell` (Cabal), `python`, or `generic`. Omit `--profile` to detect a single stack at the repo root. Review `harness.json` before running checks and commit the adoption files before branching for a task. In Copilot, ask: **"Use `harness-workflow` to take this task from a brief through local review. Don't publish it."**

## What goes in each repository?

| Layer | Where it lives | How it changes |
| --- | --- | --- |
| Copilot roles and skills | Shared harness checkout, loaded with `--plugin-dir` | All consumers pointed at that checkout see its current version. Use a release checkout if you want to pin these too. |
| Verification engine | A checked-in `.harness/harness.py` in each project | Deliberate, reviewable upgrade. Verification works without Copilot or access to the shared repository. |
| Checks, architecture, briefs, and handoffs | Each project's `harness.json`, `AGENTS.md`, `docs/`, and `tasks/` | Owned by that project. No template re-sync and no inherited language rules. |

Start with [the first-task guide](docs/CONCEPTS.md), then use [the adoption guide](docs/ADOPTING.md) to add a second project. [Architecture](docs/ARCHITECTURE.md) and [decision records](docs/adr/) explain the implementation and trade-offs.

## What the pilots showed

The Elixir pilot used the preset unchanged and ran through the planner, implementer, and independent reviewer in separate Copilot sessions. The .NET pilot replaced `dotnet test` with `dotnet run --project HarnessPilotDotnet.csproj` to run a dependency-free assertion executable. Its first failing assertion blocked review; after the fix, verification and independent review passed. Both used the same engine and task state rules. The Cabal preset has not been run against a live Haskell project.

## Influences

The [Next.js/Vercel agent environment](https://github.com/piotrberlowski/nextjs-vercel-ai-agent-env) is the primary inspiration for explicit roles, handoffs, verification, and feedback. [OpenAI's harness engineering write-up](https://openai.com/index/harness-engineering/) informed the short architecture map and the emphasis on executable checks. [Overalls](https://github.com/ghuntley/overalls) shows what a larger agent platform can become; this project starts with local Git and commands instead of a service.
