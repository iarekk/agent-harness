# Brief

## Goal and scope

- Budget: 30 minutes, unlimited tokens

Make blunt communication and strict scrutiny the defaults for the harness, and make the plan-only continuation command copyable without implying that the proposed task already exists.
Change role prompts, skills, supporting docs and focused tests; do not change engine behavior, the Git policy, or workflow gates.
Bump from 0.13.2 to 0.14.0 because default behavior changes across the plugin's roles.

## Acceptance criteria

1. The coordinator, planner, implementer, reviewer and acceptance role lead with a result, finding, decision or next action in user-facing replies and handoffs.
   They omit greetings, canned thanks or apologies, generic praise, filler narration and non-informative hedges, and critique the work rather than the person.
2. All five roles preserve meaningful uncertainty: distinguish verified from unverified, failed from not run, and known from approximate or unknown, with the consequence of missing evidence.
   Example: `Criterion 3 unverified: the patch omits the generated file.`
3. Blunt is unconditional, including for directly invoked roles, with no style setting, pass-through, validator, or `doctor` output.
   Required questions, confirmations, fixed formats, and required brief, handoff and PR content remain intact.
   Update the workflow and user-acceptance guidance with one sentence per Markdown line.
4. The reviewer records a verified or unverified result per criterion, checks each changed behavior for success- and error-path coverage where applicable, and names weak or missing tests.
   Acceptance attempts one applicable edge or error input per criterion and states when none applies or can be exercised.
   Scrutiny does not change what blocks, what passes acceptance, statuses, gates, evidence requirements, approvals, Git policy, or explicit agreement to stop work.
5. The single-brief plan-only close labels a concrete lowercase slug as a proposed placeholder, not an existing task or reference, and gives a runnable command with the recommended track or the track the user confirmed.
   Example: `Proposed task ID: concise-replies (placeholder only; not an existing task or reference).`
   Follow it with `To open it here, say "open it" or run /harness:start concise-replies --track feature. In a new conversation, paste this brief first.`
6. The coordinator checks the candidate read-only against task documents, local task state, the expected worktree path and the local branch under the configured naming pattern.
   If occupied, it proposes another slug; an unused slug is not a reservation.
7. Plan-only prints the approved brief in full and states that it exists only in the conversation; no worktree, task record or commit is created.
   The same single-brief close applies to `not yet` at track selection; the multi-brief close and generic reference syntax stay unchanged.
8. On `open it`, the coordinator offers the same slug and track as editable defaults, rechecks the slug and offers a replacement if it is now occupied.
   Normal start preflight and approval requirements remain in force.
9. Version 0.14.0 matches in the engine and plugin, the full project suite passes, and `version check` passes against the task base.
   User acceptance samples all five roles, including missing reviewer evidence and a mandatory coordinator question, and tries the plan-only close, a slug collision and `open it` in an isolated checkout.
   Record actual outcomes, including any live behavior not exercised.

## Risk and approvals

None.

## Design and rollout

Both blunt wording and strict scrutiny are defaults, not switches.
The previous opt-in `style` object is not implemented: an opt-in would leave the old default in place, and tying tone to blocking rules would change the workflow contract.
Strict scrutiny improves evidence and coverage without changing review or acceptance decisions.
The suggested slug is explicitly a placeholder because it names no task until start succeeds.
Read-only collision checks cover known local blockers, including an orphan worktree; checking only committed briefs would miss those blockers.
Roll out via the plugin after merge and reload, with no configuration migration.
