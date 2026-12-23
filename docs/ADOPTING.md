# Adopt and upgrade across projects

Run the same `init` once in each project. There is no parent Git repository, submodule, or copying of agent prompts. For example:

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
  "checks": [
    { "name": "unit-tests", "argv": ["dotnet", "test", "MyApp.slnx"] },
    { "name": "package-version", "argv": ["python3", "scripts/check_version.py"] }
  ]
}
```

Only add a version or automated acceptance check if the project needs it. If acceptance is manual, put the scenario in the brief and the observed result in the handoff. A passing command is not a substitute for human acceptance of UX or product behavior.

Fill `docs/ARCHITECTURE.md` with entry points, module boundaries, and local setup. Keep existing project instructions outside the block marked `agent-harness`. Commit the engine, config, and project guidance. Keep generated build products ignored, and make any services or data directories distinct per worktree. Only run checks from a checkout you trust.

### Upgrading deliberately

Review the change in the shared repository and choose a revision. From each project root run `python3 /path/to/reviewed/agent-harness/engine/harness.py upgrade`. This refreshes only the vendored engine and managed instruction block. Review the diff, rerun project checks, and commit. To roll back, revert that adoption commit. If you also need a pinned Copilot plugin, load it from a separate checkout at the same revision instead of your shared development checkout.
