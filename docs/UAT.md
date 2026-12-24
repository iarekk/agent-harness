# User acceptance

The harness's users are people and agents who adopt it in a project and take tasks through the engine CLI. Acceptance runs the engine under test against a throwaway project, the way an adopter would, after a clean review.

## How to run the product as a user

From the task worktree, call the engine under test directly: `python3 <worktree>/engine/harness.py <command>`. Run it from inside the throwaway project, never from this repository, so the source-repository special cases don't apply. Python 3.10 or newer and Git are the only requirements. Skills and agents can't be exercised this way; they take effect only after merge and `/skills reload`, so check them by reading.

## Isolation

Create the throwaway project with `mktemp -d` outside every worktree. It has no remote, so `doctor` reports branch protection as not checked and makes no network calls. Delete it afterwards, together with its sibling `<project>.worktrees/` folder that `worktree new` creates. Keep logs under the ignored `.harness/state/<id>/uat/` of this repository's primary checkout.

## Scenarios

### Adopt the harness and take a task through the lifecycle

- Given: an empty Git repository with a committed file `sample` containing `ready`, and `E` set to the engine under test.
- When:

  ```sh
  cd "$(mktemp -d)" && git init -q -b main && git config user.email uat@example.invalid && git config user.name UAT
  printf ready > sample && python3 "$E" init --profile generic
  printf '{"schema": 1, "checks": [{"name": "check", "argv": ["python3", "-c", "assert open(\\"sample\\").read() == \\"ready\\""]}]}\n' > harness.json
  git add . && git commit -qm "Adopt harness" && python3 "$E" doctor
  tree=$(python3 "$E" worktree new demo) && cd "$tree"
  docs=$(python3 "$E" task new demo --title Demo) && git add "$docs" && git commit -qm "Brief: demo"
  python3 "$E" task status in-progress && python3 "$E" verify --task && python3 "$E" task status in-review
  python3 "$E" task status ready            # expect: refused
  python3 "$E" task status in-uat
  python3 "$E" task status ready            # expect: refused, no acceptance result
  python3 "$E" task uat skipped             # expect: exit 2, needs --reason
  python3 "$E" task uat skipped --reason "no scenarios"
  python3 "$E" task show
  python3 "$E" task status ready && python3 "$E" task status in-pr
  ```

- Then: `init` writes `.harness/harness.py`, `AGENTS.md`, `docs/ARCHITECTURE.md`, `docs/adr/README.md`, and a starter `docs/UAT.md`; `doctor` exits 0; `in-review -> ready` reports `Not a valid transition`; `ready` from `in-uat` asks to record the acceptance result; `task uat skipped` without a reason exits 2; `task show` reports `"acceptance": {"outcome": "skipped", "reason": "no scenarios", "current": true}`; the task then reaches `ready` and `in-pr`.

### Upgrade an older adoption

- Given: a project adopted with the previous engine release (or with `docs/UAT.md` deleted and committed), and no active task.
- When: `python3 "$E" upgrade`, then `python3 "$E" doctor`.
- Then: `upgrade` prints `Added docs/UAT.md` and the managed block in `AGENTS.md` mentions `in-uat`; `doctor` exits 0. Running `upgrade` again leaves an edited `docs/UAT.md` unchanged.

## Evidence to capture

The terminal output of each scenario, saved as a log under `.harness/state/<id>/uat/`, and a one-line result per scenario in the task's `HANDOFF.md` under `## User acceptance`.

## Growing this document

Add a scenario when the engine gains a user-visible command or gate. Scenarios that are stable belong in `tests/test_engine.py` too; keep them here when they show the adopter's path end to end.
