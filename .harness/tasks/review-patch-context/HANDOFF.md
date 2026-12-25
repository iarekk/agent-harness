# Handoff

## Changes and evidence

- `engine/harness.py`: `review patch` now passes `--unified=3` to the Git call that writes the patch, so `diff.context` in the user's Git config can no longer produce zero-context (or widened) hunks. Engine `VERSION` 0.12.0 -> 0.12.1; `plugin.json` likewise.
- **Deviation from the brief's wording:** the brief says to add `--unified=3` to `PATCH_FORMAT`. `PATCH_FORMAT` is also passed to the `--raw -z` and `--numstat -z` calls that build the summary, and `-U` implies `--patch` in Git: with it there, those calls also emit the full patch text after the raw/numstat records (checked by hand with Git 2.98). The current parser happens to tolerate this, but it doubles the diff work and makes the summary parsing depend on the patch content. So the option goes only on the patch call, with a comment saying why. The effect on the written patch is the same as the brief intends.
- `tests/test_engine.py`: the hostile-config test also sets `diff.context=0`. New `test_review_patch_keeps_three_lines_of_context_whatever_diff_context_says` sets `diff.context` to `0` and then to `10`, checks that the hunk is `@@ -7,7 +7,7 @@`, and checks that a plain `git apply --index` in a detached worktree at the merge-base reproduces the task worktree's tracked files byte for byte.
- Docs: `docs/ARCHITECTURE.md` lists `--unified=3` among the forced settings; `docs/ADOPTING.md` has a 0.12.1 upgrade note (no migration).

Observed:
- Before the fix (engine 0.12.0 code), the new test failed: the patch held `@@ -10 +10 @@ line 9`, a zero-context hunk. With the fix, all 8 review-patch tests pass. The hostile-config test passed both before and after, because its edits are to one-line files where context makes no difference. The new test is the one that catches the regression.
- `python3 -m unittest discover -s tests`: 60 tests OK on Python 3.15.3.
- `verify --task review-patch-context`: `[test] PASS`.
- `version check --base origin/main`, run in a throwaway clone with these changes committed (the task worktree itself is uncommitted, so there it reports only exempt changes): `Version 0.12.0 -> 0.12.1 (patch) since origin/main`.

Remaining risks (diff.context fix):
- Not run on Python 3.10, because no 3.10 interpreter was available. The change adds no new language features, but acceptance criterion 4 is unconfirmed for 3.10.
- The "Prepare a review patch" acceptance scenario and scenario 1 haven't been run by hand. The automated tests cover the same path.

### One sentence per line (criteria 5 and 6)

- Reflowed the prose in `docs/**/*.md`, `skills/*/SKILL.md`, `agents/*.agent.md`, `README.md` and `AGENTS.md` (31 files) to one sentence per line, with no wording changes.
  This repository's `AGENTS.md` has no managed block, so the whole file is the project part.
  Committed task documents under `.harness/tasks/`, the engine's templates and `GUIDANCE` are untouched; the engine and tests didn't change in this round.
- Method: a throwaway stdlib script, not committed.
  It leaves front matter, fenced code, tables, headings, link reference definitions, HTML lines, indented code and hard-break lines as they are.
  It splits a prose line only after `.`, `?` or `!` (plus any closing `)`, quote, `*` or `_`) followed by a space and an upper-case letter or an opening backtick, bracket, emphasis, quote or parenthesis.
  It never splits inside an inline code span or a link, never after `e.g.` or `i.e.`, and never where the new line would start with a block marker (`-`, `*`, `+`, `1.`/`1)`, `#`, `>`, `|`, a fence, `<`, a setext underline, or a link reference definition).
  List continuation lines are indented to the item's text.
- Manual pass: one split the script missed was made by hand (`docs/ADOPTING.md`: "...`mix test`." / ".NET starts..."), because the next sentence starts with `.`.
  The only other unsplit sentence-like breaks are the `e.g.` and `i.e.` abbreviations (5 places), which are correct not to split.
  I spot-checked nested lists (`skills/pr/SKILL.md`) and scenario lists (`docs/UAT.md`).
- Added lines (the only wording changes): in `AGENTS.md`, "Write Markdown with one sentence per line, so a small edit shows as a small diff."; in the 0.12.1 note of `docs/ADOPTING.md`, a line saying the plugin's Markdown now has one sentence per line with the same wording, and that the managed block and the files `init` writes are unchanged.

Observed, criterion 5 proven per file against `HEAD` with a separate checker, ignoring only the two added lines; all 31 files pass:
- Text with whitespace runs collapsed to one space is identical before and after.
- The CommonMark render (markdown-it-py 4.4.0 with tables, front matter stripped), whitespace-collapsed, is identical, and the block token sequence (type, tag, nesting level) is identical.
  So headings, list items, tables, code blocks and paragraphs are unchanged.
- Front matter, fenced code, table, heading and link reference definition lines are byte-identical and in the same order.
- No new line starts with a block marker, and no list-item line was created.
- Lines over 300 characters: 25 remain, outside tables, code and headings.
  A scan for sentence boundaries outside code spans and links finds none in any of them (the one hit is the `5.` list marker), so each is a single long sentence.
- `python3 -m unittest discover -s tests`: 60 tests OK on Python 3.15.3; `verify --task review-patch-context`: `[test] PASS`.

Remaining risks (reflow):
- Python 3.10 is still not available here, so criterion 4 is still unconfirmed for 3.10 (no engine change in this round).
- The reflow touches many lines in skills and agent prompts.
  The rendered text is proven identical, but those agents read the raw Markdown, which now has more line breaks.
  This is a formatting-only change to their input and shouldn't change their behaviour, but this round didn't check it by running the agents.

## Review and disposition

Second review, of the Markdown reflow, given the generated review patch: no blocking findings. Fixed after review: the reflow had split the five bold step labels in `skills/setup/SKILL.md` after their number (`**1.` / `Find …**`); they are back on one line. Accepted as is: a parenthetical in `skills/start/SKILL.md` step 5 now sits on its own line. The whole-reflow wording check (whitespace-collapsed text identical apart from the two intended new sentences) was rerun after the fix.

Independent review, given the generated review patch: no blocking findings. The deviation (`--unified=3` only on the patch-writing call, because `-U` turns on patch output for the `--raw` and `--numstat` summary calls) was accepted. Fixed after review: `docs/ARCHITECTURE.md` now says the fixed context applies to the patch itself. Acceptance runs the scenarios by hand before `ready`.

## User acceptance

Passed, with the branch engine in throwaway projects. Scenario 1 (adopt and take a task through the lifecycle) passed as a regression. "Prepare a review patch" passed with `diff.context=0` set in the project's Git config: the output matched, the working tree was unchanged, `--include missing.txt` exited 2 and left the patch as it was, a plain `git apply --check` succeeded at the merge-base, and `git apply --index` reproduced every changed file byte for byte. An added check, a one-line change in the middle of a 20-line file, gave hunks with three lines of context under both `diff.context=0` and `diff.context=10`, while the 0.12.0 engine wrote a zero-context hunk that `git apply` rejected. The reflowed skills and docs read correctly, and rendering every changed Markdown file before and after gave identical output apart from the intended additions (the `AGENTS.md` convention line, the 0.12.1 note in `docs/ADOPTING.md`, and the `--unified=3` mention in `docs/ARCHITECTURE.md`).

## Time and usage

- Track: small, 6 acceptance criteria
- Elapsed: 26 minutes
- Tokens: about 8,198,000 (approximate)
- Budget: 90 minutes, unlimited tokens
- Overruns: none

Pull request: https://github.com/iarekk/agent-harness/pull/17
