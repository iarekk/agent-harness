# See the workflow

This page shows how a task moves, who works on it, where you decide, and what to type for small, medium and large work.
For exact commands, skills, phrases and error messages, see [the reference](REFERENCE.md).
To install the harness, see [the adoption guide](ADOPTING.md); to walk through one task step by step, see [the first-task guide](CONCEPTS.md).

## Task statuses

Every task has one status, kept in local state and changed only by `task status`.
Each arrow is a transition the engine allows, labelled with the gate it applies or the reason to take it.
The engine has no other transitions: for example, `in-review` can't go straight to `ready`, and `merged` is final.

```mermaid
stateDiagram-v2
    state "in-progress" as inProgress
    state "in-review" as inReview
    state "in-uat" as inUat
    state "in-pr" as inPr

    [*] --> planned : task new writes the brief stub
    planned --> inProgress : brief approved and committed
    inProgress --> inReview : passing evidence for the current files
    inReview --> inUat : clean review, work committed, evidence still current
    inUat --> ready : acceptance passed or skipped, approval and version gates
    ready --> inPr : PR opened, same gates as ready
    inPr --> merged : squash-merged on your request
    inReview --> inProgress : blocking findings
    inUat --> inProgress : acceptance failed
    ready --> inProgress : more changes needed
    inPr --> inProgress : PR feedback to address
    abandoned --> inProgress : reopened
    planned --> abandoned : dropped
    inProgress --> abandoned : dropped
    inReview --> abandoned : dropped
    inUat --> abandoned : dropped
    ready --> abandoned : dropped
    inPr --> abandoned : dropped
```

The gates, from the engine:

- **Evidence**: entering `in-review`, `in-uat`, `ready` or `in-pr` needs a passing `verify --task` for the current project files.
- **Clean tree**: entering `in-uat`, `ready` or `in-pr` needs the task work committed.
- **Acceptance**: entering `ready` or `in-pr` needs a current `task uat passed` or `task uat skipped` result.
- **Approvals**: entering `ready` or `in-pr` needs an approval line in the committed brief for every high-risk category whose `approvals` globs match a changed file.
- **Version**: when `harness.json` configures `version`, entering `ready` or `in-pr` needs exactly one version step for any change outside the exempt paths.

## Roles and handoffs

The coordinator is the default Copilot agent in your session: it runs the engine and the skills, and hands work to the four roles.
Rectangles are roles, rounded boxes are coordinator steps, stadiums are where the flow starts or ends, and hexagons are decisions only you make.

```mermaid
flowchart TD
    request(["You describe the change"]) --> planner["harness:planner proposes a brief"]
    planner --> approveBrief{{"Approve brief"}}
    approveBrief -->|revise| planner
    approveBrief -->|approved| track{{"Track"}}
    track -->|small or feature| start("harness:start creates the worktree")
    start --> budget{{"Budget"}}
    budget --> highRisk{{"Approve high-risk category"}}
    highRisk -->|declined| planner
    highRisk -->|approved, or none flagged| implementer["harness:implementer changes the code and runs focused checks"]
    implementer -.->|budget reached| overBudget{{"100% budget prompt"}}
    overBudget -->|extend or let it finish| implementer
    overBudget -->|stop| stopped(["Agent stopped, task stays in-progress"])
    implementer --> verify("Coordinator runs verify --task")
    verify -->|fails| implementer
    verify -->|passes| reviewer["harness:reviewer checks the patch against the brief"]
    reviewer -->|blocking findings| implementer
    reviewer -->|clean, work committed| acceptance["harness:acceptance runs the docs/UAT.md scenarios"]
    acceptance -->|failed| implementer
    acceptance -->|passed or skipped| ready("Task ready, committed locally, nothing pushed")
    ready --> openPr{{"Open a PR"}}
    openPr -->|yes| pr("harness:pr pushes and opens the PR")
    pr -->|feedback to address| implementer
    pr --> merge{{"Merge"}}
    merge -->|yes| merged(["Squash-merged and cleaned up"])
```

## Where you decide

The coordinator stops and asks you at these points; everything else runs without asking.

| Decision | Skill that asks | When |
| --- | --- | --- |
| Approve brief | `harness:harness` / `harness:start` | After the planner proposes a brief, once its open decisions are settled. |
| Track | `harness:harness` / `harness:start` | When opening the task: `small`, or `feature` when a lasting design or rollout decision is needed; "not yet" stops with the approved brief and creates nothing. |
| Base not merged | `harness:start` | When `worktree new` warns that the requested base isn't merged into the default branch. |
| Budget | `harness:start` | When opening the task: `1h`, `2h`, `3h`, a number of minutes, `unlimited`, or an estimate with its basis. |
| High-risk approval | `harness:start` / `harness:task` | For each category the brief flags, and again if a role or the `ready` gate reports an unapproved one. |
| 100% budget prompt | `harness:harness` / `harness:task` | When a time or token budget runs out: extend it, let the agent finish, or stop it. |
| Suspected stall | `harness:harness` | When the watchdog sees no progress: wait, nudge the agent, or stop it. |
| Non-blocking review findings | `harness:harness` | When the reviewer raises a finding that needs a decision but doesn't block. |
| Failed acceptance that questions the brief | `harness:uat` | When a failure suggests the brief, not the code, is wrong. |
| Acceptance scope and cost | `harness:uat` / `harness:harness` / `harness:pr` | Before delegation at the existing 80% threshold or when estimated acceptance cost exceeds remaining budget: scope, cost or unknown, carry-forward rationale, and applicable choices. |
| Open a PR | `harness:harness` / `harness:pr` | When the task is `ready`; nothing is pushed until you ask. |
| Decline a reviewer's request | `harness:pr` | Before declining a human reviewer's request or going beyond the approved brief. |
| Merge | `harness:pr` | Only when you ask; it squash-merges once the checks allow. |
| Record an ADR or feedback | `harness:pr` | After a merge, when a decision constrains future work or the workflow caused friction. |
| Submit feedback issue | `harness:feedback` | After previewing the exact sanitized content, destination, active `gh` login and host; fresh explicit approval is required even in YOLO mode. |
| Stop an agent before abandoning | `harness:task` | When you drop a task while an agent or check is still running. |
| Change repository settings | `harness:setup` | Before setting your email, merge settings, CI requirements or branch protection. |

## Project rules and feedback

Keep project-specific rules outside the `AGENTS.md` harness markers, preferably under `## Project rules`, and link to `docs/ARCHITECTURE.md` instead of copying its contents.
`init` scaffolds one empty project-rules section only when creating an absent `AGENTS.md`; existing files receive no scaffold.
`upgrade` replaces the managed content while preserving outside text byte for byte, including project rules.
When the managed block differs, `doctor` warns about replacement and advises moving project-specific rules outside first, without writing, classifying custom content, or changing exit-status semantics.

`/feedback` creates and preserves `feedback/pending/<id>.md` in the current repository checkout/worktree, even from a subdirectory.
Drafts are not automatically Git-ignored; there are no automatic commits, uploads, or issues.
The optional submission flow targets only `https://github.com/iarekk/agent-harness`, not the adopting project's origin or an enterprise host.
It previews the exact sanitized issue title and body, destination, active `gh` login, and host `github.com`, then waits for fresh explicit approval of that exact submission, even in YOLO mode.
Tool permission, initial invocation, general consent, silence, and prior approval are not submission approval.
The skill rechecks the identity before issue creation; an identity change requires a new preview and approval, never an automatic account switch.
Never send raw project data, code, paths, names, or secrets.
Cancellation, unavailable authentication, or submission failure leaves the draft intact and produces no claim of success; success returns the issue URL.
See [the feedback skill](../skills/feedback/SKILL.md) for the approval and identity-recheck procedure.

## How roles reply and check work

The coordinator, planner, implementer, reviewer, and acceptance role lead replies and handoffs with the result, finding, decision, or next action, even when invoked directly.
They omit greetings, canned thanks or apologies, generic praise, filler, and empty hedges, and critique the work rather than the person.
They distinguish verified from unverified, failed from not run, and known from approximate or unknown, with the consequence of missing evidence.
Required questions, confirmations, formats, and content still apply.

The reviewer records what is verified or unverified for each criterion and names weak or missing success- and error-path tests for each changed behavior where applicable.
Acceptance attempts one applicable edge or error input per criterion and reports what happened or why none applies or can be exercised.
This scrutiny does not change what blocks, what passes acceptance, or any workflow gate.

## Acceptance coverage after bounded fixes

After correcting only a failed acceptance command, rerun the failed step and dependent steps if independence is demonstrated; otherwise expand to affected scenarios or the relevant suite.
Carry forward only supported unaffected passes.
Failed, unexecuted, or unsupported steps never become carried-forward passes.
Each carried-forward criterion/scenario/step in the handoff ledger identifies its source commit, source engine and fingerprint, observation or retained artifact reference, and one-line unaffected rationale validated against the reviewed diff.
Missing provenance, changed prerequisites or runtime state, changed expectations, or unbounded shared-code impact expands coverage to the affected dependency closure.
When that closure cannot be established, rerun the relevant acceptance suite fully.

The corrected committed snapshot requires current passing verification and an applicable independent review disposition (or the existing justified small PR-fix exception).
Record a new aggregate outcome through `task uat`; never relabel an old acceptance record.
Every criterion needs an executed or valid carried-forward pass for an aggregate pass.
Handoffs and public verification summaries distinguish executed, carried-forward, failed, and not-run evidence with limitations and preserve earlier failures as history.
The ledger is workflow documentation with detailed artifacts in ignored task state, not a new engine record or fingerprint contract.

Run independent scenarios concurrently only with project-documented safe isolation and available separate disposable runtimes.
Report attributable results, start/end times and overlapping execution intervals, wall time, and summed scenario execution durations.
A live isolated concurrency check must demonstrate wall time below the sum, or be reported as not run with its limitation.
Otherwise run sequentially and record why; no device provisioning or automatic agent fan-out is added.

The generated UAT starter prompts for user-surface coverage, automated-test references, dependencies, isolation, owner-declared maturity, and allowed lighter acceptance.
Only an owner-authored pre-production policy can allow a single scoped pass without bypassing criteria or gates.
Agents must not infer or change maturity; only the owner can declare production.
Unknown maturity uses conservative coverage, and existing adopters' UAT documents are never overwritten.

Before acceptance delegation at the existing 80% threshold or when estimated cost exceeds remaining budget, present scope, estimated cost or unknown, carry-forward rationale, and applicable choices.
Offer supported targeted reruns, expanded coverage, an owner-authorized lighter pass when applicable, or explicit budget decisions under the watchdog policy.
Never silently skip coverage, extend budgets, or stop execution.
Shipping retains required CI, approvals, current-head validation, and protected squash merging.
See [ADR 0011](adr/0011-scope-acceptance-reruns-with-provenance.md) and [the UAT skill](../skills/uat/SKILL.md) for the ledger and decision procedure.
Skills and agents take effect after merge and `/skills reload`; no state migration is needed.

## Residual device acceptance

On both tracks, briefs and planner/start guidance require a proof level (automated test, device-only check, or document inspection) and evidence source per criterion.
Keep the Budget line first under Goal and scope and explicitly state Device gate: None or name residual observations requiring a device.
Prefer named automated UI tests; no device calls are authorized by None or a missing gate.
The implementer must not run a duplicate acceptance preflight; authorized focused device work reports purpose, snapshot/build identity, actions, and observations but does not automatically qualify as acceptance.
The reviewer flags newly duplicated device coverage as non-blocking waste while retaining blockers for missing criterion support under the approved contract.

Before every acceptance delegation, estimate actions and dumps from scenario steps including setup/probes and edge/error cases, or explain unknowns, and pass estimates and scenario-specific numeric action/dump limits to acceptance.
Do not invent universal caps or conversions to tokens or minutes.
Existing 80% warnings, cost-versus-remaining-budget decisions, and owner choices remain intact.
Prefer verified-snapshot artifacts and safe disposable emulator snapshots after checking snapshot/build identity, starting state, prerequisites, and isolation.
Unknown identity does not justify reuse or a carried-forward pass.
Search expected observations instead of retaining full dumps; screenshots are only for failure or explicitly approved visual criteria.
Batch compatible actions without dropping checkpoints, probes, or criterion support.
Use one summary ledger for criterion support and planned/actual actions, dumps, artifact counts/references, limits, and overruns with reasons.
Count each device interaction as an action, including dump requests, and count shared setup once with references.
Limits are advisory: report overruns and apply existing owner budget decisions, never silently stop execution or remove coverage.

ADR 0011 provenance, review/evidence binding, dependency closure, historical failures, aggregate `task uat`, isolation, conservative unknown maturity, and owner-only lighter acceptance remain unchanged.
No new engine parsing or gates, CI changes, retry changes, approval changes, or merge-head changes are introduced.
See [ADR 0012](adr/0012-keep-device-acceptance-residual-and-observable.md) and the synthetic ledger, independent reviewer rehearsal, and post-reload mobile trial in [UAT](UAT.md).
Release engine/plugin together at 0.17.0; guidance needs merge into the loaded plugin checkout's `main` and `/skills reload`.
The mobile trial is follow-up validation, not a release prerequisite; static checks do not prove observed role behavior or performance.

## Use it for small, medium and large work

Only two tracks exist, `small` and `feature`, and the harness has no epic or multi-task construct.
Size doesn't pick the track; whether the work needs a lasting design or rollout decision does.
The track changes four things:

- **Brief template**: `task new --track feature` adds a `## Design and rollout` section to the brief, where each decision is recorded with its reason and the rejected alternatives.
- **Planner depth**: for feature work the planner also proposes design alternatives, rollout or migration, and whether a human acceptance check is needed.
- **PR-description review**: before a feature task's pull request is opened, the reviewer checks its description against the brief, the handoff and the change; a small task gets this check only when it records decisions or approvals.
- **Estimate rates**: without three past samples, the budget estimate uses 10 minutes per acceptance criterion for `small` and 15 for `feature`.

Everything else is the same for both tracks: the worktree, the gates, the independent review and the user acceptance.

In the prompt blocks below, send each line as its own message.
Each task starts with one `/harness <request>` line.
The coordinator plans it with the planner, then asks you, in order:

1. Approve the brief.
2. Choose the track; "not yet" stops with the approved brief and creates nothing.
3. Choose the budget.
4. Agree to each high-risk category the brief flags.

Then paste the `/cwd <path>` line it gives you, so later tools start in the task's worktree, and send `/harness` to continue.

### Plan only

Ask for "plan only" or answer "not yet" when asked for the track.
For a single brief, the coordinator prints the approved brief in full and says it exists only in the conversation, with no worktree, task record, or commit created.
It checks for collisions against local task documents, task state, the expected worktree path, and the local branch under the configured naming pattern.
A collision calls for another slug, and an unused slug is not a reservation.
The close uses a concrete slug and the recommended or confirmed track, for example:

> Proposed task ID: concise-replies (placeholder only; not an existing task or reference).
>
> To open it here, say "open it" or run `/harness:start concise-replies --track feature`.
> In a new conversation, paste this brief first.

Saying "open it" requests continuation; it does not confirm the slug, track, or budget.
After read-only preflight and a collision check, the coordinator offers the slug and track as editable defaults, or offers a checked replacement if the slug is occupied, and waits for your confirmation without writing anything.
It then asks for a time budget and again waits without writing anything, even if it has to ask in a plain reply.
It rechecks the confirmed slug before creating anything and stops if a collision is unresolved or a check is unverified.
Pasting the command with a concrete slug and track supplies those two values and uses the normal budget question.
Normal start preflight and approval requirements still apply.
For a split into multiple tasks, see [Large](#large).

### Small

A bug fix or a contained change with clear expected behavior.
Describe it in one prompt, approve the brief, and choose `small`:

```text
/harness Trim surrounding whitespace from the name before formatting the greeting; a blank name should say "Hello, stranger!".
```

When the task is `ready`, publish it in plain words:

```text
open a PR
merge it
```

### Medium

Work that spans a few files or a module, such as a new command or an endpoint.
Use `feature` only when the task needs a lasting design or rollout decision, such as an API shape, a configuration format or a migration; otherwise use `small`, however many files it touches.
Ask for the decisions to be named, settle them, approve the brief, and choose the track that matches:

```text
/harness Add a CSV export to the report page, and name any decision about the file format or column names that later work will depend on.
```

Steer it while it runs, for example:

```text
where are we
extend the budget
send it back
```

### Large

Work too big for one review, such as a new subsystem.
Split it into tasks that can each be reviewed, accepted and merged on their own, and run them one after another, or in parallel only when they don't depend on each other.
Ask for the split first; "plan only" returns it without opening a task:

```text
/harness Split the reporting dashboard into independently shippable tasks; plan only.
```

Then open each task with its own `/harness <request>`, choosing its track on its own merits:

```text
/harness Build the dashboard data endpoint from that split.
```

Merge it before starting a task that depends on it, so each pull request contains one task's change:

```text
ship it
```

There's no record linking the tasks; keep the split in your own tracker or in each brief's goal.

### Drive each step yourself

You can also run the planner and the opening step yourself.
Select the planner, describe the task, and approve its brief:

```text
/agent harness:planner
Trim surrounding whitespace from the name before formatting the greeting; a blank name should say "Hello, stranger!".
```

Switch back to the default agent with `/agent`: with no argument it lists your agents, and **Default** goes back to Copilot's own agent.
Then open the task, paste the `/cwd <path>` line it gives you, and continue:

```text
/harness:start trim-names --track small
/harness
```

This path helps in two cases:

- shaping a brief over many turns in the planner's own context, which keeps the coordinator's conversation short;
- opening an already approved brief with a chosen id and track in one command.
