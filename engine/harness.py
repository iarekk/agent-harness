#!/usr/bin/env python3
"""Project-local workflow and verification for agent-assisted coding."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile


VERSION = "0.5.0"
SOURCE = Path(__file__).resolve()
ENGINE = ".harness/harness.py"
CONFIG = "harness.json"
RECORDS = ".harness/tasks"
STATE = ".harness/state"
IGNORE = b"state/\n"
DEFAULT_BRANCH = "iarekk/{id}"
CURRENT = object()
BEGIN = "<!-- agent-harness:begin -->"
END = "<!-- agent-harness:end -->"
GUIDANCE = """{begin}
# Agent workflow

- Read `docs/ARCHITECTURE.md` and the relevant `docs/adr/` entries first.
- Each task's `BRIEF.md` and `HANDOFF.md` are committed on its branch under `.harness/tasks/<id>/`.
  They are public: no secrets, local paths, or private data. Status and evidence stay local in the
  primary checkout under `.harness/state/<id>/`, which Git ignores.
- Use one Git worktree per task. Run `python3 .harness/harness.py --help`.
- Lifecycle: planned -> in-progress -> in-review -> ready -> in-pr -> merged, or abandoned.
- Verify with the project's checks. A separate reviewer checks the diff against the brief.
- Git policy (default; users need not restate it): commit task work only to the task's recorded
  branch, locally and without asking: the brief when the task starts, the work once the independent
  review has no blocking findings. Push it and open or update its pull request when the user asks for a PR or for PR feedback
  to be addressed. Merge only when the user asks: squash merge after required checks and approvals
  pass, never bypassing branch protection. Never force-push or rewrite shared branches.
{end}""".format(begin=BEGIN, end=END)

PROFILES = {
    "generic": [],
    "python": [("test", ["python3", "-m", "unittest", "discover", "-s", "tests"])],
    "elixir": [("format", ["mix", "format", "--check-formatted"]), ("test", ["mix", "test"])],
    "dotnet": [("test", ["dotnet", "test"])],
    "haskell": [("build", ["cabal", "build", "all"]), ("test", ["cabal", "test", "all"])],
}
NEXT_STATUS = {
    "planned": {"in-progress", "abandoned"},
    "in-progress": {"in-review", "abandoned"},
    "in-review": {"in-progress", "ready", "abandoned"},
    "ready": {"in-progress", "in-pr", "abandoned"},
    "in-pr": {"in-progress", "merged", "abandoned"},
    "merged": set(),
    "abandoned": {"in-progress"},
}
NEEDS_EVIDENCE = {"in-review", "ready", "in-pr"}
NEEDS_COMMIT = {"ready", "in-pr"}
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


class HarnessError(Exception):
    pass


def git(cwd, *args):
    out = subprocess.run(
        ["git", *args], cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE
    )
    if out.returncode:
        raise HarnessError(os.fsdecode(out.stderr).strip() or f"git {args[0]} failed")
    return out.stdout


def repo_root():
    return Path(os.fsdecode(git(Path.cwd(), "rev-parse", "--show-toplevel").rstrip(b"\n")))


def project_path(root, relative):
    path = root
    for part in Path(relative).parts:
        path /= part
        if path.is_symlink():
            raise HarnessError(f"Refusing to use a symlink for {path}")
    return path


def write(path, data):
    if path.exists() and path.read_bytes() == data:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        pending = Path(temp.name)
        try:
            temp.write(data)
            temp.close()
            if path.exists():
                pending.chmod(stat.S_IMODE(path.stat().st_mode))
            pending.replace(path)
        finally:
            pending.unlink(missing_ok=True)


def write_json(path, value):
    write(path, (json.dumps(value, indent=2) + "\n").encode())


def read_json(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise HarnessError(f"Cannot read {path}: {error}") from error
    if not isinstance(data, dict):
        raise HarnessError(f"{path} must contain a JSON object")
    return data


def detect(root):
    found = {
        profile
        for profile, patterns in {
            "elixir": ("mix.exs",),
            "dotnet": ("*.sln", "*.slnx", "*.csproj", "*.fsproj", "*.vbproj"),
            "haskell": ("*.cabal", "cabal.project"),
            "python": ("pyproject.toml", "setup.py"),
        }.items()
        if any(any(root.glob(pattern)) for pattern in patterns)
    }
    if len(found) > 1:
        raise HarnessError("Multiple stacks detected; choose --profile explicitly")
    return next(iter(found), "generic")


def checks(root):
    config = read_json(project_path(root, CONFIG))
    if type(config.get("schema")) is not int or config["schema"] != 1:
        raise HarnessError(f"{CONFIG}: expected schema 1")
    entries = config.get("checks")
    if not isinstance(entries, list) or not entries:
        raise HarnessError(f"{CONFIG}: configure at least one check before verifying")
    seen = set()
    result = []
    for entry in entries:
        if not isinstance(entry, dict):
            raise HarnessError(f"{CONFIG}: each check must be an object")
        name, argv = entry.get("name"), entry.get("argv")
        timeout = entry.get("timeout_seconds", 300)
        if not isinstance(name, str) or not SLUG.fullmatch(name) or name in seen:
            raise HarnessError(f"{CONFIG}: check names must be unique slugs")
        if (not isinstance(argv, list) or not argv or not argv[0]
                or not all(isinstance(arg, str) and "\0" not in arg for arg in argv)):
            raise HarnessError(f"{CONFIG}: {name} needs a nonempty argument array")
        if type(timeout) is not int or timeout < 1:
            raise HarnessError(f"{CONFIG}: {name} needs a positive timeout_seconds")
        result.append((name, argv, timeout))
        seen.add(name)
    return result


def managed_agents(path):
    text = path.read_bytes().decode("utf-8") if path.exists() else ""
    if BEGIN not in text and END not in text:
        separation = "" if not text or text.endswith("\n\n") else "\n" if text.endswith("\n") else "\n\n"
        return text + separation + GUIDANCE + "\n"
    if text.count(BEGIN) != 1 or text.count(END) != 1 or text.index(BEGIN) > text.index(END):
        raise HarnessError("AGENTS.md has invalid harness markers; repair them first")
    return text[:text.index(BEGIN)] + GUIDANCE + text[text.index(END) + len(END):]


def init(root, args):
    engine, config, agents = (project_path(root, name) for name in (ENGINE, CONFIG, "AGENTS.md"))
    if SOURCE == root / "engine/harness.py":
        raise HarnessError("The harness source repo is already configured; run init in a project repo")
    if config.exists() and args.profile:
        if args.profile != read_json(config).get("profile"):
            raise HarnessError(f"{CONFIG} exists; edit project checks directly to change profiles")
    guide = managed_agents(agents)
    starters = [(project_path(root, name), content) for name, content in STARTERS.items()]
    if not config.exists():
        profile = args.profile or detect(root)
        entries = [{"name": name, "argv": argv} for name, argv in PROFILES[profile]]
        write_json(config, {"schema": 1, "profile": profile, "checks": entries})
    if not engine.exists():
        write(engine, SOURCE.read_bytes())
    write(project_path(root, ".harness/.gitignore"), IGNORE)
    if not agents.exists() or BEGIN not in agents.read_bytes().decode("utf-8"):
        write(agents, guide.encode())
    for path, content in starters:
        if not path.exists():
            write(path, content.encode())
    print(f"Harness initialized in {root}; review {CONFIG} before running verify.")
    protected, detail = branch_protection(root)
    if protected is not True:
        state = "is missing" if protected is False else "could not be confirmed"
        print(f"Warning: default branch protection {state} ({detail}). Agents rely on it to block direct pushes.")


def upgrade(root, _args):
    engine, agents = (project_path(root, name) for name in (ENGINE, "AGENTS.md"))
    if not engine.is_file() or not project_path(root, CONFIG).is_file():
        raise HarnessError("Run init before upgrading")
    if SOURCE == engine:
        raise HarnessError("Run upgrade with engine/harness.py from a reviewed harness checkout")
    guide = managed_agents(agents)
    local = local_records(root)
    active = [ident for ident, status in local if status in ACTIVE]
    if active:
        raise HarnessError(f"Finish or abandon active tasks before upgrading: {', '.join(active)}")
    state = project_path(primary_checkout(root), STATE)
    clashes = [ident for ident, _ in local if (state / ident).exists()]
    if clashes:
        raise HarnessError(f"Task state already exists for {', '.join(clashes)} under {state}")
    write(engine, SOURCE.read_bytes())
    write(project_path(root, ".harness/.gitignore"), IGNORE)
    write(agents, guide.encode())
    records = project_path(primary_checkout(root), RECORDS)
    for ident, _ in local:
        state.mkdir(parents=True, exist_ok=True)
        (records / ident).rename(state / ident)
        print(f"Moved local task record {ident} to {STATE}/{ident}")
    if local and not any(records.iterdir()):
        records.rmdir()
    print(f"Vendored harness {VERSION}; review the Git diff before committing.")
    legacy = legacy_records(root)
    if legacy:
        print(f"Obsolete committed task records: {', '.join('tasks/' + name for name in legacy)}. "
              "Remove them with git rm -r in this upgrade's pull request.")


def primary_checkout(root):
    first = git(root, "worktree", "list", "--porcelain", "-z").split(b"\0", 1)[0]
    return Path(os.fsdecode(first[len(b"worktree "):]))


def local_records(root):
    """(id, status) of engine 0.4.0 records: untracked task.json under .harness/tasks/ in the primary checkout."""
    primary = primary_checkout(root)
    folder = project_path(primary, RECORDS)
    if not folder.is_dir():
        return []
    tracked = {os.fsdecode(name) for name in git(primary, "ls-files", "-z", "--", RECORDS).split(b"\0") if name}
    found = []
    for path in sorted(folder.glob("*/task.json")):
        if f"{RECORDS}/{path.parent.name}/task.json" in tracked or path.parent.is_symlink():
            continue
        try:
            status = read_json(path).get("status")
        except HarnessError:
            status = None
        found.append((path.parent.name, status))
    return found


ACTIVE = ("in-progress", "in-review", "ready", "in-pr")


def task_dir(root, ident):
    """Local, ignored machine state shared by every worktree: task.json and evidence.json."""
    return project_path(primary_checkout(root), f"{STATE}/{ident}")


def documents_dir(root, ident):
    """Committed documents on the task branch: BRIEF.md and HANDOFF.md."""
    return project_path(root, f"{RECORDS}/{ident}")


def branch_worktree(root, branch):
    """The checkout that has the branch checked out, if any."""
    path = None
    for line in git(root, "worktree", "list", "--porcelain", "-z").split(b"\0"):
        if line.startswith(b"worktree "):
            path = Path(os.fsdecode(line[len(b"worktree "):]))
        elif line == b"branch refs/heads/" + branch.encode():
            return path
    return None


def current_branch(root):
    branch = git(root, "rev-parse", "--abbrev-ref", "HEAD").strip().decode()
    if branch == "HEAD":
        raise HarnessError("Check out the task branch; HEAD is detached")
    return branch


def read_task(root, ident):
    task = read_json(task_dir(root, ident) / "task.json")
    if (task.get("id") != ident or task.get("status") not in tuple(NEXT_STATUS)
            or task.get("track") not in ("small", "feature")
            or not isinstance(task.get("title"), str) or not isinstance(task.get("branch"), str)):
        raise HarnessError(f"Invalid task record for {ident}")
    return task


def all_tasks(root):
    for entry in sorted(project_path(primary_checkout(root), STATE).glob("*/task.json")):
        if SLUG.fullmatch(entry.parent.name):
            yield read_task(root, entry.parent.name)


def task_new(root, args):
    if not args.title.strip():
        raise HarnessError("The task title cannot be blank")
    if primary_checkout(root) == root:
        raise HarnessError("Create the task from its worktree; run worktree new first")
    branch = current_branch(root)
    if any(task["branch"] == branch for task in all_tasks(root)):
        raise HarnessError(f"Another task already uses {branch}")
    documents, folder = documents_dir(root, args.id), task_dir(root, args.id)
    if documents.exists():
        raise HarnessError(f"{RECORDS}/{args.id} already exists on this branch; task ids are permanent, choose another")
    if folder.exists():
        raise HarnessError(f"Task {args.id} already has local state in {folder}")
    folder.mkdir(parents=True)
    record = {"id": args.id, "title": args.title, "track": args.track, "status": "planned", "branch": branch}
    if args.base:
        record["base"] = args.base
    write_json(folder / "task.json", record)
    design = "\n## Design and rollout\n\nOutline decisions, trade-offs, and migration if relevant.\n" if args.track == "feature" else ""
    documents.mkdir(parents=True)
    write(documents / "BRIEF.md", ("# Brief\n\n## Goal and scope\n\n## Acceptance criteria\n" + design).encode())
    write(documents / "HANDOFF.md", b"# Handoff\n\n## Changes and evidence\n\n## Review and disposition\n")
    print(documents)


def current_task(root):
    branch = current_branch(root)
    for task in all_tasks(root):
        if task["branch"] == branch:
            return task["id"]
    raise HarnessError(f"{branch} is not a task branch; name the task or switch to its worktree")


def task_show(root, args):
    ident = args.id or current_task(root)
    task = read_task(root, ident)
    tree = branch_worktree(root, task["branch"])
    task["documents"] = str(documents_dir(tree, ident)) if tree else f"{RECORDS}/{ident} on {task['branch']}"
    task["state"] = str(task_dir(root, ident))
    print(json.dumps(task, indent=2))


def task_list(root, _args):
    for task in all_tasks(root):
        print(f"{task['id']}\t{task['status']}\t{task['branch']}\t{task['title']}")


def require_task_branch(root, ident):
    expected = read_task(root, ident)["branch"]
    if current_branch(root) != expected:
        raise HarnessError(f"Switch to the task worktree on {expected}")


def fingerprint(root, ident):
    """Hash project inputs, skipping only this task's documents and the local state folder."""
    documents = re.compile(re.escape(f"{RECORDS}/{ident}/").encode() + rb"[^/]+\.md")
    state = f"{STATE}/".encode()
    paths = git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
    digest = hashlib.sha256()
    for name in sorted(set(paths.split(b"\0")) - {b""}):
        if name.startswith(state) or documents.fullmatch(name):
            continue
        path = root / os.fsdecode(name)
        # A tracked directory can be replaced locally by a symlink.
        if any(parent.is_symlink() for parent in path.parents if parent.is_relative_to(root)):
            raise HarnessError(f"Cannot record evidence through a symlinked directory: {path}")
        file_digest = hashlib.sha256()
        try:
            mode = path.lstat().st_mode
        except FileNotFoundError:
            kind = b"missing"
        else:
            if stat.S_ISLNK(mode):
                kind = b"symlink"
                file_digest.update(os.fsencode(os.readlink(path)))
            elif stat.S_ISREG(mode):
                kind = b"executable" if mode & stat.S_IXUSR else b"file"
                with path.open("rb") as stream:
                    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                        file_digest.update(chunk)
            else:
                raise HarnessError(f"Cannot record evidence for {path}; expected a file, not a submodule or special file")
        digest.update(name + b"\0" + kind + b"\0" + file_digest.digest())
    return digest.hexdigest()


def task_status(root, args):
    if args.status is None:
        args.id, args.status = None, args.id
    if args.status not in NEXT_STATUS:
        raise HarnessError(f"Unknown status {args.status}; expected one of {', '.join(NEXT_STATUS)}")
    if args.id is not None and not SLUG.fullmatch(args.id):
        raise HarnessError(f"Invalid task id {args.id}")
    args.id = args.id or current_task(root)
    task = read_task(root, args.id)
    require_task_branch(root, args.id)
    old, new = task["status"], args.status
    if new not in NEXT_STATUS[old]:
        raise HarnessError(f"Not a valid transition: {old} -> {new}")
    if new in NEEDS_COMMIT and git(root, "status", "--porcelain", "--untracked-files=normal"):
        raise HarnessError(f"Commit the task work on {task['branch']} first")
    if new in NEEDS_EVIDENCE:
        evidence = task_dir(root, args.id) / "evidence.json"
        if not evidence.exists():
            raise HarnessError(f"Run verify --task {args.id} first")
        result = read_json(evidence)
        if (result.get("passed") is not True or result.get("task") != args.id
                or result.get("engine") != VERSION
                or result.get("fingerprint") != fingerprint(root, args.id)):
            raise HarnessError(f"Passing evidence is missing or stale; rerun verify --task {args.id}")
    task["status"] = new
    write_json(task_dir(root, args.id) / "task.json", task)
    print(f"{args.id}: {old} -> {new}")


def verify(root, args):
    if args.task is CURRENT:
        args.task = current_task(root)
    evidence_path = None
    if args.task:
        read_task(root, args.task)
        require_task_branch(root, args.task)
        evidence_path = task_dir(root, args.task) / "evidence.json"
        record = {"task": args.task, "engine": VERSION, "passed": False}
        write_json(evidence_path, record)
        before = fingerprint(root, args.task)
    results = {}
    for name, argv, timeout in checks(root):
        print(f"[{name}] {argv!r}", flush=True)
        try:
            code = subprocess.run(argv, cwd=root, timeout=timeout).returncode
        except subprocess.TimeoutExpired:
            print(f"[{name}] timed out after {timeout}s", file=sys.stderr)
            code = 124
        except OSError as error:
            print(f"[{name}] {error}", file=sys.stderr)
            code = 126
        results[name] = code
        print(f"[{name}] {'PASS' if code == 0 else f'FAIL ({code})'}", flush=True)
    passed = all(code == 0 for code in results.values())
    if evidence_path is not None:
        if before != fingerprint(root, args.task):
            print("Project inputs changed during verification; rerun on a stable snapshot.", file=sys.stderr)
            passed = False
        record.update(passed=passed, fingerprint=before, checks=results)
        write_json(evidence_path, record)
        print(evidence_path)
    return 0 if passed else 1


def worktree_path(root, ident):
    primary = primary_checkout(root)
    return project_path(primary.parent, f"{primary.name}.worktrees/{ident}")


def run_quiet(root, *argv, env=None):
    try:
        out = subprocess.run(argv, cwd=root, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=30,
                             stdin=subprocess.DEVNULL, env={**os.environ, **env} if env else None)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return os.fsdecode(out.stdout).strip() if out.returncode == 0 else None


def branch_name(root, ident):
    config = project_path(root, CONFIG)
    pattern = read_json(config).get("branch", DEFAULT_BRANCH) if config.exists() else DEFAULT_BRANCH
    if not isinstance(pattern, str) or "{id}" not in pattern:
        raise HarnessError(f"{CONFIG}: branch must be a pattern containing {{id}}")
    user = ""
    if "{user}" in pattern:
        user = run_quiet(root, "git", "config", "harness.user") or (
            shutil.which("gh") and run_quiet(root, "gh", "api", "user", "--jq", ".login"))
        if not user:
            raise HarnessError("Set your branch owner once: git config --global harness.user <github-login>")
    try:
        return pattern.format(user=user, id=ident)
    except (KeyError, IndexError, ValueError) as error:
        raise HarnessError(f"{CONFIG}: branch pattern supports only {{user}} and {{id}}") from error


def worktree_new(root, args):
    if args.base is None and git(root, "status", "--porcelain", "--untracked-files=normal"):
        raise HarnessError("Commit or stash pending changes, or choose an explicit --base")
    path = worktree_path(root, args.id)
    if path.exists():
        raise HarnessError(f"Worktree path already exists: {path}")
    branch = args.branch or branch_name(root, args.id)
    git(root, "check-ref-format", "--branch", branch)
    base = git(root, "rev-parse", "--verify", "--end-of-options", (args.base or "HEAD") + "^{commit}")
    git(root, "worktree", "add", "-b", branch, str(path), base.strip().decode("ascii"))
    head = default_branch(root)
    if args.base and head and run_quiet(root, "git", "merge-base", "--is-ancestor", base.strip().decode("ascii"), head) is None:
        print(f"Warning: {args.base} is not merged into {head}. A pull request to {head} will include its changes; "
              f"record --base {args.base} on the task to stack the pull request instead.", file=sys.stderr)
    print(path)


def worktree_list(root, _args):
    sys.stdout.buffer.write(git(root, "worktree", "list"))


def worktree_remove(root, args):
    path = worktree_path(root, args.id)
    if root == path:
        raise HarnessError("Run worktree remove from a different checkout")
    if not path.is_dir() or os.fsdecode(git(path, "rev-parse", "--show-toplevel").rstrip(b"\n")) != str(path):
        raise HarnessError(f"No task worktree at {path}")
    branch = current_branch(path)
    status = None
    if (task_dir(root, args.id) / "task.json").exists():
        require_task_branch(path, args.id)
        status = read_task(root, args.id)["status"]
    git(root, "worktree", "remove", str(path))
    print(f"Removed {path}")
    if status in FINISHED:
        retire(root, args.id, branch, args.keep_record, args.keep_branch)
    else:
        print(f"Kept branch {branch} and any task state")


FINISHED = ("merged", "abandoned")


def retire(root, ident, branch, keep_record=False, keep_branch=False):
    """Delete a finished task's local branch and state; its committed documents stay in Git."""
    if branch and not keep_branch and run_quiet(root, "git", "rev-parse", "--verify", "--quiet",
                                                f"refs/heads/{branch}") is not None:
        git(root, "branch", "-D", "--", branch)
        print(f"Deleted local branch {branch}")
    if not keep_record and task_dir(root, ident).exists():
        shutil.rmtree(task_dir(root, ident))
        print(f"Deleted task state {ident}")


def worktree_clean(root, args):
    """Remove worktrees, local branches, and state of every merged or abandoned task."""
    run_quiet(root, "git", "fetch", "--prune", "--quiet", "origin")
    folder = project_path(primary_checkout(root), STATE)
    finished = [path.parent.name for path in sorted(folder.glob("*/task.json"))
                if json.loads(path.read_text(encoding="utf-8")).get("status") in FINISHED] if folder.is_dir() else []
    if not finished:
        print("No merged or abandoned tasks to clean up")
    for ident in finished:
        task = read_task(root, ident)
        path = worktree_path(root, ident)
        if path.is_dir():
            if path == root:
                print(f"Skipped {ident}: it is the current checkout")
                continue
            if git(path, "status", "--porcelain", "--untracked-files=normal"):
                print(f"Skipped {ident}: {path} has uncommitted changes")
                continue
            git(root, "worktree", "remove", str(path))
            print(f"Removed {path}")
        retire(root, ident, task.get("branch"), args.keep_record, args.keep_branch)


def feedback_new(root, args):
    path = project_path(root, f"feedback/pending/{args.id}.md")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as file:
        file.write(f"# {args.title}\n\n## Friction observed\n\n## Reusable improvement\n\n## How to verify it\n")
    print(path.relative_to(root))


def feedback_list(root, _args):
    for path in sorted(project_path(root, "feedback/pending").glob("*.md")):
        print(path.relative_to(root))


STARTERS = {
    "docs/ARCHITECTURE.md": "# Architecture\n\nDescribe the system, entry points, and boundaries here.\n",
    "docs/adr/README.md": "# Decisions\n\nRecord durable decisions and their trade-offs here.\n",
}


def legacy_records(root):
    """Task folders that engine 0.1.0 committed under tasks/<id>/."""
    tracked = set(os.fsdecode(name) for name in git(root, "ls-files", "-z", "--", "tasks").split(b"\0") if name)
    return sorted({name.split("/")[1] for name in tracked
                   if re.fullmatch(r"tasks/[^/]+/task\.json", name)
                   and f"tasks/{name.split('/')[1]}/HANDOFF.md" in tracked})


def default_branch(root):
    head = run_quiet(root, "git", "symbolic-ref", "--short", "refs/remotes/origin/HEAD")
    return head if head and head.startswith("origin/") else None


def vendored_version(path):
    match = re.search(rb'^VERSION = "([^"]+)"$', path.read_bytes(), re.MULTILINE)
    return match[1].decode() if match else "unknown"


def doctor(root, _args):
    """Report each setup item; exit 1 if anything is missing or broken. Never writes."""
    print(f"Harness {VERSION} in {root}")
    failed = False

    def report(item, detail, state, ok=True):
        nonlocal failed
        failed |= not ok
        print(f"[{item}] {detail}: {state}")

    outdated = False
    engine = None if SOURCE == root / "engine/harness.py" else project_path(root, ENGINE)
    if engine is None:
        report("engine", "engine/harness.py", f"source {VERSION}")
    elif not engine.is_file():
        report("engine", ENGINE, "missing; run init", ok=False)
    else:
        found = vendored_version(engine)
        outdated = found != VERSION
        report("engine", ENGINE, found if found == VERSION
               else f"{found}, outdated; upgrade to {VERSION} when no task is in flight")
    configured = []
    try:
        configured = checks(root)
        report("config", CONFIG, f"{len(configured)} check(s)")
    except HarnessError as error:
        report("config", CONFIG, f"invalid or missing ({error})", ok=False)
    if SOURCE != root / "engine/harness.py":
        agents = project_path(root, "AGENTS.md")
        try:
            text = agents.read_bytes().decode("utf-8") if agents.exists() else ""
            if BEGIN not in text:
                report("agents", "AGENTS.md managed block", "missing; run init", ok=False)
            else:
                current = managed_agents(agents) == text
                report("agents", "AGENTS.md managed block", "current" if current else "outdated; upgrade refreshes it")
        except (HarnessError, UnicodeError) as error:
            report("agents", "AGENTS.md managed block", str(error), ok=False)
        ignore = project_path(root, ".harness/.gitignore")
        ignored = ignore.is_file() and "state/" in ignore.read_text().split()
        report("records", ".harness/.gitignore", "ignores state/" if ignored
               else "missing; upgrade adds it" if outdated else "missing; run init", ok=ignored or outdated)
        tracked = [os.fsdecode(name) for name in git(root, "ls-files", "-z", "--", ".harness").split(b"\0")
                   if name and os.fsdecode(name).rsplit("/", 1)[-1] in ("task.json", "evidence.json")]
        report("records", "tracked task state", "none" if not tracked else
               f"{', '.join(tracked)}; remove with git rm --cached", ok=not tracked)
        for name in STARTERS:
            present = project_path(root, name).is_file()
            report("docs", name, "present" if present else "missing; run init", ok=present)
    if SOURCE != root / "engine/harness.py":
        legacy = legacy_records(root)
        report("legacy", "committed task records", "none" if not legacy else
               f"{', '.join('tasks/' + name for name in legacy)}; remove them in the upgrade pull request",
               ok=not legacy or outdated)
    for name, argv, _ in configured:
        executable = argv[0]
        if os.path.dirname(executable):
            path = root / executable
            available = path.is_file() and os.access(path, os.X_OK)
        else:
            available = shutil.which(executable) is not None
        report(name, executable, "available" if available else "missing", ok=available)
    protected, detail = branch_protection(root)
    report("protection", detail, {True: "protected", False: "NOT protected", None: "not checked"}[protected],
           ok=protected is not False)
    target = github_target(root)
    if target:
        repo, branch = target
        email = run_quiet(root, "git", "config", "user.email") or ""
        if not email:
            report("identity", "git user.email", "missing; set it before committing", ok=False)
        else:
            noreply = email.endswith("@users.noreply.github.com")
            report("identity", f"git user.email {email}", "GitHub no-reply" if noreply else
                   "not a GitHub no-reply address; GitHub rejects pushes (GH007) if email privacy blocks it")
        reachable = run_quiet(root, "git", "-c", "core.askPass=true", "ls-remote", "--exit-code", "origin", "HEAD",
                              env={"GIT_TERMINAL_PROMPT": "0", "GIT_SSH_COMMAND": (run_quiet(root, "git", "config", "core.sshCommand") or "ssh")
                                   + " -o BatchMode=yes"})
        can_push = shutil.which("gh") and run_quiet(root, "gh", "api", f"repos/{repo}", "--jq", ".permissions.push")
        if reachable is None:
            report("push", "origin", "unreachable; unlock your key (ssh-add) or check credentials", ok=False)
        else:
            report("push", "origin", {"true": "authenticated, write access", "false": "authenticated, NO write access"}
                   .get(can_push, "authenticated"), ok=can_push != "false")
        rules = run_quiet(root, "gh", "api", f"repos/{repo}/rules/branches/{branch}", "--jq", "[.[].type] | join(\",\")") \
            if shutil.which("gh") else None
        legacy_checks = run_quiet(root, "gh", "api", f"repos/{repo}/branches/{branch}/protection/required_status_checks",
                                  "--jq", ".contexts | length") if shutil.which("gh") else None
        settings = run_quiet(root, "gh", "api", f"repos/{repo}", "--jq",
                             '"\\(.squash_merge_commit_title)/\\(.squash_merge_commit_message) '
                             '\\(.delete_branch_on_merge) \\(.allow_auto_merge)"') if shutil.which("gh") else None
        if settings:
            squash, delete_branch, auto_merge = settings.split()
            report("merge", "squash commit", "PR title and description" if squash == "PR_TITLE/PR_BODY" else
                   f"{squash}; set PR_TITLE/PR_BODY so merge commits keep the PR's decisions")
            report("merge", "delete branch on merge", "on" if delete_branch == "true" else
                   "off; merged branches pile up on GitHub")
            report("merge", "auto-merge", "allowed" if auto_merge == "true" else
                   "off; merging when checks pass needs the session to wait")
        if rules is not None or legacy_checks is not None:
            required = "required_status_checks" in (rules or "").split(",") or legacy_checks not in (None, "0")
            workflows = [path.name for path in root.glob(".github/workflows/*.y*ml")]
            report("ci", f"{repo} {branch}", "required status checks" if required else
                   "no required status checks; workflows run but don't gate merges, so auto-merge won't wait for them"
                   if workflows else "no required status checks; merges rely on local checks only")
    return 1 if failed else 0


def github_target(root):
    """Return (owner/repo, default branch) for a GitHub origin, or None."""
    url = run_quiet(root, "git", "config", "--get", "remote.origin.url")
    match = re.search(r"github\.com[:/]([\w.-]+)/([\w.-]+?)(?:\.git)?/?$", url or "")
    if not match:
        return None
    repo = f"{match[1]}/{match[2]}"
    head = default_branch(root)
    branch = head.split("/", 1)[1] if head else shutil.which("gh") and run_quiet(
        root, "gh", "repo", "view", repo, "--json", "defaultBranchRef", "--jq", ".defaultBranchRef.name")
    return (repo, branch) if branch else None


def branch_protection(root):
    """Return (True|False|None, detail) for the GitHub default branch of origin."""
    url = run_quiet(root, "git", "config", "--get", "remote.origin.url")
    match = re.search(r"github\.com[:/]([\w.-]+)/([\w.-]+?)(?:\.git)?/?$", url or "")
    if not match:
        return None, "origin is not a GitHub repository"
    repo = f"{match[1]}/{match[2]}"
    if not shutil.which("gh"):
        return None, f"{repo} (install gh to check)"
    head = run_quiet(root, "git", "symbolic-ref", "--short", "refs/remotes/origin/HEAD")
    branch = head.split("/", 1)[1] if head and "/" in head else run_quiet(
        root, "gh", "repo", "view", repo, "--json", "defaultBranchRef", "--jq", ".defaultBranchRef.name")
    if not branch:
        return None, f"{repo} (default branch unknown)"
    legacy = run_quiet(root, "gh", "api", f"repos/{repo}/branches/{branch}", "--jq", ".protected")
    rules = run_quiet(root, "gh", "api", f"repos/{repo}/rules/branches/{branch}", "--jq", "length")
    if legacy == "true" or rules not in (None, "0"):
        return True, f"{repo} {branch}"
    if legacy == "false" and rules == "0":
        return False, f"{repo} {branch}"
    if legacy is None and rules is None:
        return None, f"{repo} {branch} (GitHub API unavailable)"
    return None, f"{repo} {branch} (rules unreadable; private repos need a paid plan for protection)"


def slug(value):
    if len(value) > 64 or not SLUG.fullmatch(value):
        raise argparse.ArgumentTypeError("expected a lowercase slug of at most 64 characters")
    return value


def parser():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--version", action="version", version=VERSION)
    commands = cli.add_subparsers(dest="command", required=True)

    def command(group, name, handler, help_text, *, ident=False):
        sub = group.add_parser(name, help=help_text)
        sub.set_defaults(handler=handler)
        if ident:
            sub.add_argument("id", type=slug)
        return sub

    command(commands, "init", init, "adopt the harness in this Git repo").add_argument("--profile", choices=PROFILES)
    command(commands, "upgrade", upgrade, "refresh managed files from this engine")
    command(commands, "doctor", doctor, "check whether verification tools are available")
    command(commands, "verify", verify, "run project checks").add_argument(
        "--task", type=slug, nargs="?", const=CURRENT, help="record evidence for a task (default: the current task branch)")
    command(commands, "version", lambda _root, _args: print(VERSION), "print engine version")

    tasks = commands.add_parser("task", help="manage task records").add_subparsers(required=True)
    new = command(tasks, "new", task_new, "create a task record", ident=True)
    new.add_argument("--title", required=True)
    new.add_argument("--track", choices=("small", "feature"), default="small")
    new.add_argument("--base", help="branch the pull request targets (default: the repository default)")
    command(tasks, "list", task_list, "list task records")
    command(tasks, "show", task_show, "show task metadata and paths (default: the current task branch)").add_argument(
        "id", type=slug, nargs="?")
    status = command(tasks, "status", task_status, "move a task to its next status: [id] status")
    status.add_argument("id", metavar="[id]")
    status.add_argument("status", nargs="?", help=f"one of {', '.join(NEXT_STATUS)}")

    trees = commands.add_parser("worktree", help="manage isolated task checkouts").add_subparsers(required=True)
    tree = command(trees, "new", worktree_new, "create a worktree and task branch", ident=True)
    tree.add_argument("--base", help="commit to start from (default: HEAD)")
    tree.add_argument("--branch", help=f"branch name (default: harness.json branch pattern, else {DEFAULT_BRANCH})")
    command(trees, "list", worktree_list, "list Git worktrees")
    remove = command(trees, "remove", worktree_remove, "remove a clean task worktree", ident=True)
    clean = command(trees, "clean", worktree_clean, "remove worktrees, branches, and state of all finished tasks")
    for sub in (remove, clean):
        sub.add_argument("--keep-record", action="store_true", help="keep finished tasks' local state")
        sub.add_argument("--keep-branch", action="store_true", help="keep finished tasks' local branches")

    feedback = commands.add_parser("feedback", help="record reusable workflow improvements").add_subparsers(required=True)
    command(feedback, "new", feedback_new, "record feedback locally", ident=True).add_argument("--title", required=True)
    command(feedback, "list", feedback_list, "list pending feedback")
    return cli


def main():
    args = parser().parse_args()
    try:
        return args.handler(None if args.command == "version" else repo_root(), args) or 0
    except (HarnessError, OSError, UnicodeError) as error:
        print(f"harness: {error}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
