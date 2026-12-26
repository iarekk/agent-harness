# Brief

## Goal and scope

- Budget: 30 minutes, unlimited tokens

Give a developer new to the harness one place to see the workflow, honest guidance on what to type for small, medium and large work, and install steps for new and existing projects.
Add a cheat-sheet, glossary and troubleshooting section, and a stdlib test that fails when engine commands, statuses, transitions, skills, agents or quoted engine messages drift from the docs.
Patch version bump 0.13.0 to 0.13.1 in `engine/harness.py` and `plugin.json`, because `tests/` is not version-exempt; no engine or plugin behavior changes.

In scope:
- `docs/WORKFLOW.md` (new): a Mermaid `stateDiagram-v2` of every status and transition with gates labelled, a Mermaid flowchart of roles and handoffs with user decision points as a distinct node shape, a "Where you decide" table naming the asking skill, and usage patterns for small, medium and large work with literal prompts.
- `docs/REFERENCE.md` (new): every CLI subcommand with a one-line purpose, every skill as `harness:<name>` with trigger phrases, the four agents, the plain-language steering phrases, a glossary, and troubleshooting entries that quote real engine messages.
- `docs/ADOPTING.md`: "Start a new project" (greenfield) and "Add to an existing project" (brownfield) sections, linking README for the plugin install rather than copying it.
- Trims and links: README links both new pages; CONCEPTS links REFERENCE instead of listing steering phrases inline; ARCHITECTURE lists `tests/test_docs.py`.
- `tests/test_docs.py` (new, stdlib only): derives subcommands from the engine's parser and statuses from `NEXT_STATUS` by importing the engine, and checks REFERENCE and WORKFLOW against them.
- `AGENTS.md`: one bullet requiring `docs/WORKFLOW.md` and `docs/REFERENCE.md` to change with any added, renamed or removed subcommand, status, transition, gate, skill, agent, profile or `harness.json` key, enforced by `tests/test_docs.py`.
- `docs/UAT.md`: a "Follow the install guide" scenario that runs the greenfield and brownfield steps in throwaway repos.

Out of scope: engine behavior or the managed `AGENTS.md` block written into adopting projects; new tracks, size classes or multi-task constructs; skill or agent edits; new project dependencies or CI changes; a docs site; guides for acceptance criteria, per-stack examples, an FAQ or contributor guide (later).

## Acceptance criteria

1. `docs/WORKFLOW.md` has exactly one `stateDiagram-v2` block whose status edges, after resolving aliases, equal the engine's `NEXT_STATUS` plus `[*] --> planned`; for example `abandoned --> in-progress` is present and `in-review --> ready` is absent, and `tests/test_docs.py` asserts it.
2. WORKFLOW has a Mermaid `flowchart` naming `harness:planner`, `harness:implementer`, `harness:reviewer` and `harness:acceptance`, with user-decision nodes including "Approve brief", "Budget", "Approve high-risk category", "100% budget prompt", "Open a PR" and "Merge".
3. WORKFLOW's "Where you decide" table has one row per user decision, each naming the skill that asks it, for example "High-risk approval | `harness:start` / `harness:task`".
4. WORKFLOW's usage section says only the `small` and `feature` tracks exist, lists what the track changes (brief template, planner depth, PR-description review, and estimate rates of 10 and 15 minutes per criterion), and says the harness has no epic or multi-task construct.
5. Small, Medium and Large subsections each have at least one fenced prompt using only real entry points: `/harness`, `/harness:start <id> --track small|feature`, `/agent harness:planner`, or phrases from the `harness:task` table; Medium chooses `feature` by whether a lasting design decision is needed, not by size; Large splits work into independently shippable tasks.
6. ADOPTING's greenfield section shows `git init`, an initial commit, `init` resolving to the `generic` profile, adding a real check, `verify` and `doctor`, and quotes `configure at least one check before verifying`; acceptance confirms the profile and message in a throwaway repo.
7. ADOPTING's brownfield section covers running `doctor` first, an adoption branch, `--profile` for mixed stacks, preserved `AGENTS.md`, `docs/ARCHITECTURE.md` and `docs/UAT.md`, and replacing profile checks with real commands; acceptance confirms `Multiple stacks detected; choose --profile explicitly` and that existing `AGENTS.md` text survives `init`.
8. `tests/test_docs.py` asserts every subcommand path from the engine's parser, such as `task budget`, `review patch` and `worktree clean`, appears in `docs/REFERENCE.md`.
9. It asserts every `skills/<name>` appears in REFERENCE as `harness:<name>` and every `agents/<name>.agent.md` name appears there.
10. The handoff records mutation checks: removing `worktree clean` from REFERENCE, or the `abandoned` edge from WORKFLOW, fails the test naming the missing item, and restoring it passes.
11. REFERENCE has a glossary and at least 6 troubleshooting entries, and the test asserts every message REFERENCE marks as an engine message appears verbatim in `engine/harness.py`.
12. `AGENTS.md` has the docs-currency bullet naming `tests/test_docs.py`; README links both new pages; CONCEPTS links REFERENCE instead of listing steering phrases; ARCHITECTURE lists `tests/test_docs.py`.
13. Every Mermaid block in WORKFLOW renders without errors with the Mermaid CLI (`mmdc`), and all new and changed Markdown has one sentence per line.
14. Both version files read `0.13.1`, `version check` passes, and the configured suite passes.

## Risk and approvals

None.

## Design and rollout

- **Two new pages and install steps in ADOPTING.** `WORKFLOW.md` explains, `REFERENCE.md` is for lookup, and install stays where adoption already lives. Rejected: one long guide mixing narrative and lookup, and extending CONCEPTS only, which would bury the diagrams.
- **The drift test checks names, the state diagram, and quoted engine messages.** It derives the lists from the engine rather than copying them, and a quoted message that no longer exists is the most misleading drift for a newcomer. Rejected: also checking flags, profiles and config keys (more maintenance for less value now), and an instruction without a test.
- **The keep-docs-current rule lives in this repository's `AGENTS.md` only.** These docs exist only here, and the reviewer already flags undocumented behavior changes in every project. Rejected: adding harness-specific rules to the shipped reviewer and gardening roles.
- **Size maps onto the existing tracks honestly.** Medium work uses `feature` only when it needs a lasting design or rollout decision; large work is split into separate tasks. Rejected: defining medium as `feature` by size, and inventing a multi-task construct.
- **Diagrams are rendered locally with the Mermaid CLI during implementation and acceptance**, installed at user level outside the repository. The project keeps no Node dependency and CI is unchanged; the structural test runs everywhere, and rendering is a local check.
