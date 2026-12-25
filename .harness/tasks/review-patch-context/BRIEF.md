# Brief

## Goal and scope

- Budget: 90 minutes, unlimited tokens

`review patch` reports success but writes zero-context hunks when the user's Git config sets `diff.context=0`, and a plain `git apply` then rejects the patch at the reported base (reported from a .NET pilot's 0.12.0 upgrade, and reproduced). Set the context explicitly so the patch is the same whatever the user's config. Track: small; 6 acceptance criteria. Engine and plugin 0.12.0 -> 0.12.1 (patch): a bug fix with no new surface.

Verified: with `diff.context=0` Git writes `@@ -4 +4 @@` hunks that `git apply` rejects without `--unidiff-zero`; with an explicit `--unified=3` the same change applies. `diff.suppressBlankEmpty`, `diff.interHunkContext`, `diff.algorithm`, `core.quotePath` and `diff.mnemonicPrefix` don't stop the patch from applying once the context and prefixes are explicit.

In scope:
- Add `--unified=3` to the forced diff options (`PATCH_FORMAT`) in `engine/harness.py`.
- Extend the existing hostile-config replay test so it also sets `diff.context=0`, and add a focused regression test that a patch generated under `diff.context=0` applies with a plain `git apply --index` at the reported base and reconstructs the working tree.
- Mention the fixed context in `docs/ARCHITECTURE.md`'s list of forced settings and add a 0.12.1 note in `docs/ADOPTING.md`.
- Version bump in `engine/harness.py` and `plugin.json`.

Added at the user's request after review (same patch release): **one sentence per line in Markdown.** Long paragraph lines make small edits show as whole multi-kilobyte lines in diffs: in this task's own review patch, about 14 KB of 23 KB was two re-shown documentation lines. That makes edits hard to spot in reviews and on GitHub, and makes parallel edits to the same paragraph conflict.
- Reflow the prose in `docs/**/*.md`, `skills/*/SKILL.md`, `agents/*.agent.md`, `README.md` and the project part of `AGENTS.md` to one sentence per line, without changing any wording.
- Don't touch YAML front matter, fenced code blocks, tables, headings, link reference definitions, or the managed block in `AGENTS.md`. Never break inside an inline code span or a link, and never start a new line with something Markdown would read as a block marker (`-`, `*`, `+`, `1.`, `#`, `>`, `|`, a fence). Continuation lines of a list item are indented to the item's text.
- Add one line to the project part of `AGENTS.md`: write Markdown with one sentence per line.
- Leave committed task documents under `.harness/tasks/` as they are, and leave the engine's templates and `GUIDANCE` unchanged.

Out of scope: other diff options, behaviour changes to skills or agents, and `GUIDANCE`.

## Acceptance criteria

1. With `diff.context=0` (and with `diff.context=10`) in the user's Git config, `review patch` writes hunks with three lines of context, and a plain `git apply --index <patch>` in a detached worktree at the reported merge-base succeeds and reproduces the task worktree's tracked and included files byte for byte.
2. The new regression test fails on engine 0.12.0 and passes with the fix; the existing review-patch tests pass unchanged apart from the added config in the hostile-config test.
3. `docs/ARCHITECTURE.md` lists the fixed context among the forced settings, and `docs/ADOPTING.md` has a 0.12.1 note.
5. **Reflow changes no wording.** For every reflowed file, collapsing all whitespace runs to a single space gives identical text before and after, and the rendered structure is unchanged: the same headings, list items, tables, code blocks and front matter. Lines that still exceed 300 characters are only table rows, code, headings, or a single long sentence.
6. **Convention recorded.** The project part of `AGENTS.md` says to write Markdown with one sentence per line.
4. `python3 -m unittest discover -s tests` passes on Python 3.10 and the current 3.x, and `version check` reports `0.12.0 -> 0.12.1 (patch)`.

## Risk and approvals

None.

## Design and rollout

- **Fix the context at Git's default of three lines.** Why: it's what `git apply` expects by default and what reviewers read; explicit options already override prefixes, colour and external diff tools for the same reason. Rejected: telling reviewers or users to apply with `--unidiff-zero` (fragile, and the patch should replay as is); reading and overriding config values one by one (more code for the same result).
- **One sentence per line** (semantic line breaks). Why: Markdown renders it identically, a one-word edit shows as one short changed line, and different sentences of a paragraph merge cleanly. Token savings are negligible; the gain is review precision and fewer conflicts. Rejected: a fixed wrap width (an edit reflows the rest of the paragraph); leaving long lines.
- **Patch bump** to 0.12.1. Adopters get it through `upgrade`, with no migration. Acceptance: run the "Prepare a review patch" scenario with `diff.context=0` set, plus scenario 1 as a regression.
