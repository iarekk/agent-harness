# Brief

## Goal and scope

- Budget: 180 minutes, unlimited tokens

Give the independent reviewer the actual change under review. Add an engine command, `review patch`, that writes one patch file of the task's change against its agreed base, and update the review, coordinator and PR skills and the reviewer agent to create that patch and hand it over. Track: feature; 12 acceptance criteria. Engine and plugin 0.11.1 -> 0.12.0 (minor): a new command and changed skill procedures; nothing existing changes or is removed.

Problem (seen in this repository and in a .NET pilot): `harness:reviewer` has only the `read` and `search` tools, so it can't run Git. Reviews and PR-description checks received file paths without the diff, which led to second passes and "couldn't see the diff" caveats. A plain `git diff` also leaves out new untracked files: replaying an upgrade that way lost 4 of its 12 files.

Verified facts (main at 2af5033, engine 0.11.1):
- `agents/reviewer.agent.md` declares `tools: ["read", "search"]` and already says "If the diff or base is missing, ask the coordinator for it."
- `skills/review` asks the coordinator to collect "the diff against the agreed base, including uncommitted changes" and name untracked files, and already passes an absolute path into the primary checkout's `.harness/state/<id>/` (`evidence.json`). `skills/harness` step 4 says "Pass the current diff, base, brief, and evidence". `skills/pr` step 4 checks the draft against "`BRIEF.md`, `HANDOFF.md`, and the diff".
- `change_base(root, task, ref=None)` resolves the base (explicit ref, else the task's `base`, else `origin/HEAD`, else the default local branch) and returns its merge-base with `HEAD`; the version and approval gates use it.
- `task_dir(root, id)` is `.harness/state/<id>/` in the primary checkout, ignored by Git and skipped by `fingerprint()`, so a file written there doesn't stale evidence.
- `GUIDANCE` says only "A separate reviewer checks the diff against the brief."
- ADR 0001: the plugin is shared across projects; each project pins its own engine, which gets new commands only through `upgrade`.

In scope:
- **Engine command** `review patch [--task <id>] [--base <ref>] [--include <path>]... [--binary]`.
  - Runs in the task's worktree. `--task` defaults to the current task branch; a `--task` that doesn't match the checked-out branch is refused as `require_task_branch` does.
  - Resolves the base with `change_base` (an explicit `--base` wins).
  - Copies the worktree's real index into a temporary directory outside the repository and, under `GIT_INDEX_FILE`, stages tracked changes (`add -u`) and the `--include` paths, then diffs the merge-base against that index. The patch therefore holds committed, staged and unstaged changes plus the selected untracked files, as they are in the working tree.
  - Writes `.harness/state/<id>/review.patch` in the primary checkout, replacing any earlier one; removes the temporary index on success and on error.
  - Prints the patch path, `Base: <name> (<short commit>)`, one summary line per file (status and path, binary files marked), the patch size in bytes and lines, and `Untracked, not included:` listing every non-ignored untracked file not selected (or `none`).
  - Forces a portable patch whatever the user's Git config: `--no-ext-diff --no-textconv --no-color`, explicit `a/` and `b/` prefixes, and `--full-index` with `--binary`.
- **Skills and agent.**
  - `skills/review`: run `review patch` from the task worktree with `--include` for each untracked file that belongs to the change; resolve every file on the not-included list; pass the patch path to the reviewer, plus the patch inline when it's at most 50 KB; say the patch is the change under review.
  - `skills/harness` step 4: create the patch before launching the reviewer.
  - `skills/pr` step 4: create the patch for the description check.
  - `agents/reviewer`: treat the supplied patch as the change under review, read sources for context, and say which files it couldn't see in full (for example binary files). Still ask for the patch or diff when none is supplied.
  - Fallback in each skill: when `python3 .harness/harness.py review patch --help` fails (an older vendored engine), use the current procedure.
- **Docs**: `docs/ARCHITECTURE.md`, a 0.12.0 note in `docs/ADOPTING.md`, a new `docs/UAT.md` scenario "Prepare a review patch".
- Tests in `tests/test_engine.py`; version bump in `engine/harness.py` and `plugin.json`.

Out of scope:
- Changing `GUIDANCE`, `init`, `doctor`, or any gate or transition. `review patch` never blocks a transition and no gate reads the patch.
- Giving the reviewer shell or Git tools.
- Ignored files, submodule contents, use without a task, `--stdout` or JSON output.
- `skills/pr` merge step 2 and `skills/uat`.
- Making the patch a stated default in the managed guidance for adopters; that is decided after the pilot, in a separate task.

## Acceptance criteria

1. **Writes and reports.** In a task worktree with a committed change, `review patch` exits 0, writes `.harness/state/<id>/review.patch` in the primary checkout and prints its absolute path, `Base: <name> (<short commit>)`, one line per changed file with its status (for example `M sample`, `A notes.txt`, `D old.txt`), and the size in bytes and lines. Running it again replaces the file.
2. **Whole change against the merge-base.** The patch contains a committed change, a staged-only change, an unstaged change, a deletion, an executable-bit change, and a staged new file that hasn't been committed. A commit added to the base branch after the fork doesn't appear, not even reversed. Where staged and working-tree versions differ, the patch shows the working-tree content.
3. **Base selection.** With no flag the base matches `change_base`. `--base <ref>` overrides it. `--base nope` exits 2 with `Cannot resolve nope`; when no base resolves at all the command exits 2 and names `--base`. In both cases no patch file is created or replaced.
4. **Selected untracked files.** `--include new.txt` and `--include newdir` (a directory with two untracked files, one with a space in its name) put those files in the patch as new files. An unselected untracked `stray.txt` is absent and listed under `Untracked, not included:`. With nothing left out, the command prints `Untracked, not included: none`. Ignored files are neither listed nor included.
5. **Bad `--include`.** A missing path, an ignored path, and a path outside the repository each exit 2 with a message naming the path; no patch file is created or replaced and no temporary index is left behind.
6. **Real repository untouched.** Before and after the command (and after a refused run) these are byte-identical: `git diff --cached`, `git diff`, `git status --porcelain=v1 -z --untracked-files=all`, `git rev-parse HEAD`, the current branch, `git stash list` and `git for-each-ref`. No file is added to the worktree or the Git directory, and no commit or ref is created.
7. **Patch reconstructs the working tree.** In a separate detached worktree at the merge-base, `git apply --index <patch>` succeeds, and its tracked files plus the included files then match the task worktree's byte for byte, executable bits included. This holds with `diff.noprefix=true`, `color.ui=always` and `diff.external` pointing at a script that prints junk.
8. **Binary handling.** Without `--binary`, a changed binary file appears as Git's `Binary files … differ`, the summary marks it `(binary)`, and the output says the patch doesn't carry binary content and to use `--binary` to replay it. With `--binary`, criterion 7's apply also reproduces the binary file byte for byte.
9. **Task resolution and evidence.** With no `--task`, a non-task branch exits 2 with `is not a task branch`. `--task other` from a different task's worktree exits 2 with `Switch to the task worktree on <branch>`. After `verify --task`, running `review patch` leaves evidence current: `task status in-review` succeeds without another `verify`. With no change against the base, it writes an empty patch, prints `No changes against <name>`, and exits 0.
10. **Skills and agent.** `skills/review`, `skills/harness` step 4 and `skills/pr` step 4 tell the coordinator to run `review patch` with `--include` for the change's untracked files, resolve every file on the not-included list (include it, or say why it isn't part of the change), and pass the patch path plus the patch inline when it's at most 50 KB; each states the fallback for engines without the command. `agents/reviewer.agent.md` treats the supplied patch as the change under review and reports files it couldn't fully see. `GUIDANCE` is unchanged.
11. **Docs.** `docs/ARCHITECTURE.md` describes `review patch` (base resolution, temporary index, what it includes, the not-included list, location under local state, binary behaviour, and that it never blocks a transition or affects evidence). `docs/ADOPTING.md` has a 0.12.0 note. `docs/UAT.md` has "Prepare a review patch": in a throwaway project, a committed, a staged and an unstaged change plus one included and one unselected untracked file; it checks the output, the unchanged `git status --porcelain`, and a clean `git apply --check` on a worktree at the base.
12. **Tests and version.** `python3 -m unittest discover -s tests` passes on Python 3.10 and the current 3.x. `version check` reports `0.11.1 -> 0.12.0 (minor)`. UAT scenario 1 and the new scenario pass in a throwaway project.

## Risk and approvals

None. The command only reads Git and writes one ignored file in local state; it deletes nothing the user owns and changes no authentication, secrets, configuration or gates.

## Design and rollout

- **Pilot scope: the skills use the command whenever the project's engine has it, with today's procedure as the fallback; the managed guidance, `init` and `doctor` stay unchanged.** Why: this repository runs the engine from source, so the pilot starts here as soon as the change merges; adopters see a difference only after they choose to `upgrade` their pinned engine, and then only in how the coordinator prepares a review, never in a gate. Making it a stated default in the managed block is decided after the pilot. Rejected: using it unconditionally (breaks adopters on older engines); an opt-in flag in `harness.json` (config and doctor surface for a read-only helper); wording only this repository follows (hard to state and untestable).
- **Build the patch through a copy of the real index** under `GIT_INDEX_FILE`, then diff the merge-base against that index. Why: the real index, working tree, branch and refs stay untouched; staged new files and intent-to-add entries carry over; untracked files go in only when selected. Rejected: `read-tree HEAD` (loses staged new files); `git stash create` (can't select untracked files); joining `git diff` with `--no-index` diffs (fragile with modes, names and binaries); a temporary commit or branch (breaks the no-commit rule).
- **Untracked files are opt-in and always listed.** Why: the coordinator knows which new files belong to the change, and the list means nothing is silently dropped. Rejected: including every untracked file (scratch files and logs, possible local data); including none (repeats the 4-of-12 loss).
- **Binary content needs `--binary`.** Why: the reviewer reads text, and binary blobs can make the patch too big to pass inline. Rejected: always `--binary` (bloat); dropping binaries (hides them).
- **Portable output whatever the user's Git config.** Why: the patch must read and apply the same on any machine.
- **Patch in local state, passed by path and inline when at most 50 KB.** Why: it's ignored and outside the fingerprint, and the reviewer already reads `evidence.json` from the same folder. Rejected: writing it into the worktree (an untracked file that stales evidence); stdout only (lost in long output).
- **The patch follows the working tree, not the index**, where they differ, because verification and acceptance run on the working tree.
- **Acceptance:** UAT scenario 1 as a regression plus the new scenario. Skills and the agent are checked by reading before merge and confirmed on the first review in this repository after merge and `/skills reload`.
- **Minor bump** to 0.12.0. Adopters get it through `upgrade`, with no migration; the managed block is unchanged.
