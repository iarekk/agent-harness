# Handoff

## Changes and evidence

Implementer handoff; all changes are uncommitted in the task worktree.

### What changed

- `docs/WORKFLOW.md` (new): one `stateDiagram-v2` block with every `NEXT_STATUS` edge plus `[*] --> planned`, hyphenated statuses aliased (`state "in-progress" as inProgress`), each edge labelled with its gate or reason, and the five engine gates listed below it.
  A `flowchart` of the four roles and coordinator steps, with user decisions as hexagons: "Approve brief", "Budget", "Approve high-risk category", "100% budget prompt", "Open a PR", "Merge".
  A "Where you decide" table (Decision, Skill that asks, When) with 15 rows, including "High-risk approval | `harness:start` / `harness:task`".
  A usage section: only `small` and `feature` exist, no epic or multi-task construct, the four things the track changes (brief template, planner depth, PR-description review, 10 and 15 minutes per criterion), and Small, Medium and Large subsections with fenced prompts using `/agent harness:planner`, `/harness:start <id> --track ...`, `/harness`, and `harness:task` phrases.
- `docs/REFERENCE.md` (new): Commands table (20 paths derived from the parser), Skills (12, with trigger phrases), Agents (4), Steering phrases, Glossary (22 terms), and Troubleshooting (16 rows) with a dedicated `Engine message` column; each code span in that column is a fixed fragment of an engine message.
- `docs/ADOPTING.md`: new "Start a new project" and "Add to an existing project" sections linking the README for the plugin install; the existing `harness.json` text now sits under a new "Configure checks" heading so it doesn't read as part of the brownfield steps.
- `tests/test_docs.py` (new, stdlib only): imports `engine/harness.py` with `importlib` and checks REFERENCE's Commands table against the parser's subcommand paths (both directions), the Skills and Agents tables against `skills/*/SKILL.md` and `agents/*.agent.md` (both directions), that every `harness:<name>` in both pages exists, the state diagram's edges against `NEXT_STATUS` plus `[*] --> planned` (both directions, aliases resolved), the flowchart's agents and decision hexagons, one asking skill per "Where you decide" row, at least 6 troubleshooting rows each quoting a message found verbatim in `engine/harness.py`, and a glossary of at least 10 terms.
- `AGENTS.md`: docs-currency bullet naming `tests/test_docs.py`.
- `README.md` links both new pages; `docs/CONCEPTS.md` links the reference's steering phrases instead of listing them; `docs/ARCHITECTURE.md` lists `tests/test_docs.py`.
- `docs/UAT.md`: new "Follow the install guide" scenario covering both ADOPTING sections in throwaway repositories.
- `engine/harness.py` and `plugin.json`: version line only, `0.13.0` to `0.13.1`.

### Facts verified before writing

Engine `0.13.0`/`0.13.1` run from the worktree in `mktemp -d` repositories outside every worktree:

- Importing the engine has no side effects: it has no top-level statements other than imports, constants, definitions and the `__main__` guard; importing it from an empty temporary directory created no files and installed no signal handler.
- Greenfield: `init` works before any commit and resolves an empty root (or one with only `README.md`) to `"profile": "generic"` with `"checks": []`.
  `verify` exits 2 with `harness: harness.json: configure at least one check before verifying`; `doctor` exits 1 with the same text on its `[config]` line.
  After adding a check, `verify` prints `[test] PASS` and `doctor` exits 0 with `[config] harness.json: 1 check(s)`.
- `worktree new` needs an initial commit: in a repository with no commits it exits 2 with Git's `fatal: Needed a single revision` (with or without `--base`); with uncommitted adoption files it exits 2 with `Commit or stash pending changes, or choose an explicit --base`; after committing it prints the worktree path.
- Brownfield: `doctor` before adoption exits 1, reports `[engine] .harness/harness.py: missing; run init`, and writes nothing.
  With `mix.exs` and `pyproject.toml`, `init` exits 2 with `harness: Multiple stacks detected; choose --profile explicitly` and writes nothing.
  `init --profile generic` appends the managed block after the existing `AGENTS.md` text, leaves existing `docs/ARCHITECTURE.md` and `docs/UAT.md` byte-identical, and adds only `.harness/`, `docs/adr/` and `harness.json`.
  `init --profile python` afterwards exits 2 with `harness.json exists; edit project checks directly to change profiles`.
- The `docs/UAT.md` "Follow the install guide" scripts were extracted from the file and run as written with `E` set to this worktree's engine; every expected observation matched.

### Checks run

- `PYTHONPATH=tests python3 -m unittest test_docs -v`: 8 tests, OK (Python 3.15; the test file also parses with `ast.parse(..., feature_version=(3, 10))`; no Python 3.10 interpreter is installed locally, so 3.10 itself is left to CI).
- `PYTHONPATH=tests python3 -m unittest test_engine -k version`: 9 tests, OK (the version-related engine tests, as a sanity check for the version bump).
- `python3 engine/harness.py --version`: prints `0.13.1`.
- `python3 engine/harness.py version check`: exit 0, `Only exempt paths changed since origin/main; no bump required`.
  This reads committed files at `HEAD`, where only the brief has changed so far, so it says nothing yet about this change; the coordinator needs to rerun it after committing (AC 14).
- Mermaid: each Mermaid block of `docs/WORKFLOW.md` was extracted with a small Python regex into a `mktemp -d` directory outside the repository and rendered with the user-level Mermaid CLI: `mmdc -i workflow-1.mmd -o workflow-1.svg -q` (the `stateDiagram-v2`) and `mmdc -i workflow-2.mmd -o workflow-2.svg -q` (the `flowchart`), both exit 0, no `Syntax error` in either SVG, and the SVGs contain the expected labels such as `in-progress`, `abandoned`, `100% budget prompt` and `harness:acceptance`.
  Control: a deliberately broken flowchart made `mmdc` exit 1 with a parse error; a broken `stateDiagram-v2` fragment still exited 0, so `mmdc` alone is lenient for state diagrams, and the structural test is the stronger check there.
- One sentence per line: a regex scan of every added line in changed Markdown and every line of the new pages, outside code fences and per table cell, found one table cell with two sentences in REFERENCE, now fixed; the rescan is clean.
  Fenced prompts are single sentences too.
- No local paths in the new or changed docs (searched for home and temp directory prefixes).

### Mutation checks (AC 10)

Each run used a backup copy outside the repository and restored it byte-for-byte (`cmp`) afterwards.

1. Removing the `` `worktree clean` `` row from REFERENCE's Commands table (its only occurrence): `PYTHONPATH=tests python3 -m unittest test_docs` failed 1 of 8 with `docs/REFERENCE.md Commands table is missing: worktree clean`; after restoring, OK.
2. Removing `abandoned --> inProgress : reopened` from WORKFLOW's state diagram: failed 1 of 8 with `docs/WORKFLOW.md state diagram is missing: abandoned --> in-progress`; after restoring, OK.
3. Extra: changing a quoted message to `Multiple stacks found; choose --profile explicitly` failed with `docs/REFERENCE.md quotes an engine message not in engine/harness.py: Multiple stacks found; choose --profile explicitly`; adding `inReview --> ready` failed with `docs/WORKFLOW.md state diagram has edges the engine lacks: in-review --> ready`; both restored, OK.

### Skipped, and why

- The full configured suite, plain `verify` and `verify --task` were not run: the coordinator owns them at the review boundary.
- `version check` on the committed change: needs the coordinator's commit first, as above.

### Remaining risks

- The test reads argparse's private `_actions` and `_SubParsersAction` to list subcommands; these have been stable for years but aren't public API.
- The test checks names, edges and quoted messages, not prose: purposes, trigger phrases, the "Where you decide" rows and the usage guidance can still drift, which the new `AGENTS.md` bullet and review are meant to catch.
- Troubleshooting quotes fixed fragments of messages built with f-strings (such as `Not a valid transition`); the full text a user sees includes the task, status or path.
- The usage prompts were checked against the skills and CONCEPTS by reading, not run in a Copilot session; each `/agent harness:planner` step is followed by the request as a separate message, as CONCEPTS describes.

## Review and disposition

- The independent review found no blocking findings and confirmed each acceptance criterion against the engine, skills and agents.
- Its accuracy findings were fixed: troubleshooting rows now match where each acceptance and evidence message actually fires, and add the `in-pr` acceptance message and the missing-evidence message.
  WORKFLOW now says to send each prompt line separately and to paste the `/cwd` line after `/harness:start`, and UAT now renders the diagrams with `mmdc` where it's installed.
- Left as is: the brief's design bullets keep their approved multi-sentence wording, and the `AGENTS.md` rule keeps naming profiles and `harness.json` keys, which ADOPTING documents.
- The coordinator ran `python3 .harness/harness.py verify --task` after the fixes: all 68 tests passed.
  The re-review confirmed every fix with no blockers.
- After acceptance, four wording follow-ups from its newcomer notes:
  - a Track decision node in the WORKFLOW flowchart, now required by the drift test;
  - a Git identity note in the greenfield steps;
  - what `/agent` with no argument does;
  - the expected pre-adoption `doctor` `[config]` line.

  An independent review found no blocking findings.
  The `/agent` sentence was then aligned with the Copilot CLI documentation ("/agent lists your agents ... Default goes back to Copilot's own agent"); that edit is wording only.
- The coordinator reran `python3 .harness/harness.py verify --task`: all tests passed.
- Disposition: no blockers, for `engine: 0.13.1` and `fingerprint: 37eb2a81722b778fb7025bd4808ba2ab62be679ad96eccdd840e761e488d4005`.

## User acceptance

Passed on snapshot 704202f: all 14 criteria.
The "Follow the install guide" scenario ran as written in throwaway greenfield and brownfield repos, and every expected exit code and message matched.
`mmdc` 12.2.0 rendered both WORKFLOW diagrams with no error output.
The AC 10 mutation checks failed as expected, naming the missing item, and passed again once the files were restored.
Deferred: live Copilot prompts and GitHub's Mermaid rendering, because skills load only after merge and `/skills reload`, and GitHub isn't available here.
Non-blocking newcomer notes:
- The flowchart has no Track decision node, although the table lists one.
- The greenfield steps assume a Git identity is set.
- `/agent` with no argument isn't explained.
- Before adoption, brownfield `doctor` prints a noisy `[config]` line; that comes from the engine and is out of scope here.

All four notes were addressed in the docs (see Review and disposition).
Affected steps were rerun:
- both WORKFLOW diagrams render with `mmdc`, exit 0, with no syntax errors;
- `test_docs` passes 8 tests, including the Track node and the Track table row;
- before adoption, `doctor` prints `[config] harness.json: invalid or missing (Cannot read …: [Errno 2] No such file or directory …)`, as ADOPTING now quotes.

## Time and usage

- Track: feature, 14 acceptance criteria
- Elapsed: 41 minutes
- Tokens: about 17,934,000 (approximate)
- Budget: 60 minutes, unlimited tokens
- Overruns: time 30 -> 60 minutes at 30 minutes (extended)

## Pull request

https://github.com/iarekk/agent-harness/pull/20
