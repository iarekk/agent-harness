# Agent harness

- Start with `docs/ARCHITECTURE.md`; consult `docs/adr/` before changing the workflow contract.
- This is the harness source repository.
  `.harness/harness.py` is a symlink to `engine/harness.py`, so the harness skills run here unchanged.
  Edit only `engine/harness.py`.
  Skill and agent changes take effect after they merge to `main` in the checkout the plugin loads, followed by `/skills reload`.
- Keep the engine compatible with Python 3.10 and free of third-party packages.
  Put stack-specific commands in project config, not in agent prompts.
- Write Markdown with one sentence per line, so a small edit shows as a small diff.
- Update `docs/WORKFLOW.md` and `docs/REFERENCE.md` in the same change that adds, renames or removes a subcommand, status, transition, gate, skill, agent, profile or `harness.json` key; `tests/test_docs.py` enforces the parts it can derive from the engine and the plugin.
- For task work use a separate worktree, record acceptance criteria in the brief, and get independent review.
  Follow the Git policy in ADRs 0004 and 0005: commit only to the task branch, push or open a PR when asked, squash-merge only on request without bypassing protection.
