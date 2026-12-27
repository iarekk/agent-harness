# Clarify project rules and add approved GitHub feedback submission

## Goal and scope

- Budget: 30 minutes, unlimited tokens

Make durable project-rule placement discoverable and let users submit generic harness feedback to GitHub after reviewing the exact content, destination, and authenticated identity.
Keep the local draft and existing adoption behavior intact.
Do not migrate project rules, retrofit sections into existing files, modify other projects, or add automatic publishing.

## Acceptance criteria

1. Managed `AGENTS.md` guidance says project-specific rules belong outside the harness markers, preferably under `## Project rules`, and explains that `upgrade` preserves outside text while replacing managed content.
2. When `init` creates an absent `AGENTS.md`, exactly one empty `## Project rules` section follows the end marker, with a single-line HTML comment describing project rules and recommending a link to `docs/ARCHITECTURE.md` instead of copied contents.
3. Existing files, including empty files, files without markers, files with project rules, and valid managed files, receive no automatic scaffold and retain their existing text.
   Repeated `init` remains byte-for-byte idempotent and invalid markers retain their existing refusal behavior.
4. `upgrade` refreshes only the existing managed region, preserving prefix and suffix bytes, including project rules and mixed line endings, without adding or duplicating a project-rules section.
   A focused regression shows an inside-marker addition removed while an outside rule survives.
5. `doctor` explicitly warns that `upgrade` replaces a differing managed block and advises moving project-specific rules outside first.
   The warning stays advisory, writes nothing, preserves exit-status semantics, and does not claim to classify custom content.
6. `/feedback` creates and preserves a local draft at `feedback/pending/<id>.md` in the current repository checkout/worktree and offers optional submission to `iarekk/agent-harness` on `github.com`.
   Before submission it shows the exact sanitized issue title and body, destination, and active `gh` login and host, and obtains a fresh explicit approval for that exact submission even in YOLO mode.
   Tool permission, initial feedback invocation, general consent, silence, and prior approval are not submission approval.
   Recheck the identity before creating the issue; an identity change requires a new preview and approval.
   Never switch accounts automatically or send raw project data, code, paths, names, or secrets.
   Cancellation, unavailable authentication, or submission failure leaves the draft intact and produces no claim of success; successful submission returns the issue URL.
   Skill and public docs explain local placement, absence of automatic commits/uploads/issues, lack of automatic Git ignoring, and the opt-in submission flow.
   Regression coverage exercises draft location from subdirectories and linked worktrees, listing, overwrite refusal, and the enforceable skill/documentation contract.

## Risk and approvals

- Approved: auth by iarekk on 2026-12-27: Approve the auth-related scope described above: read and recheck the effective github.com login, then create an issue only after explicit approval of the exact sanitized content, account, host, and destination; never change accounts or publish automatically.

## Design and rollout

Create the project-rules scaffold only when `init` creates an absent file.
Retrofitting existing files was rejected to preserve project ownership and idempotence.
Strengthen the existing doctor advisory rather than adding content classification or a blocking gate.
Keep local feedback creation in the host-neutral engine and implement opt-in GitHub submission in the skill using `gh`.
The target is explicitly `github.com/iarekk/agent-harness`, not the adopting project's origin or an enterprise host.
Show the effective authenticated identity for this host without exposing tokens and never change authentication automatically.
Require an interactive, fresh explicit approval of the displayed content, account, host, and destination even when tool execution is preapproved.
Declined, canceled, unavailable, or ambiguous approval means no submission.
Use a minor version bump from `0.14.0` to `0.15.0` in the engine and plugin together because opt-in submission adds a user-facing capability.
Update the workflow and reference documentation together with the changed skill contract, preserving one sentence per Markdown line.
Users receive skill changes after their plugin checkout is updated and skills are reloaded.
Adopted projects receive managed guidance through explicit upgrade; existing project-rules sections need no migration.
Focused implementation checks precede coordinator-owned configured verification, independent review, and disposable-repository user acceptance.
Do not create a live GitHub issue merely to test this feature.
