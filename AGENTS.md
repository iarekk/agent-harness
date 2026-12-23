# Agent harness

- Start with `docs/ARCHITECTURE.md`; consult `docs/adr/` before changing the workflow contract.
- This is the harness source repository. Use `python3 engine/harness.py verify` here. Adopted projects use `.harness/harness.py`.
- Keep the engine compatible with Python 3.9 and free of third-party packages. Put stack-specific commands in project config, not in agent prompts.
- For task work use a separate worktree, record acceptance criteria in the brief, and get independent review. Commit only to the assigned branch. Ask before publishing and leave merges to a human.
