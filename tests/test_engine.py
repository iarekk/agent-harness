import datetime
import json
import os
import re
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest


SOURCE = Path(__file__).resolve().parents[1] / "engine" / "harness.py"
VERSION = re.search(r'^VERSION = "([^"]+)"$', SOURCE.read_text(), re.MULTILINE).group(1)


class HarnessTest(unittest.TestCase):
    def setUp(self):
        area = tempfile.TemporaryDirectory()
        self.addCleanup(area.cleanup)
        self.repo = Path(area.name).resolve() / "project with spaces"
        self.repo.mkdir()
        self.git("init", "-b", "main")
        self.git("config", "user.name", "Harness Test")
        self.git("config", "user.email", "harness@example.invalid")
        self.git("config", "harness.user", "tester")

    def git(self, *args, cwd=None):
        return subprocess.run(
            ["git", *args], cwd=cwd or self.repo, capture_output=True, text=True, check=True
        ).stdout

    def cli(self, *args, cwd=None, code=0, source=SOURCE):
        result = subprocess.run(
            [sys.executable, str(source), *args], cwd=cwd or self.repo,
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def configure(self, root, *entries, **extra):
        (root / "harness.json").write_text(json.dumps({"schema": 1, "checks": entries, **extra}))

    def setup_task(self, **extra):
        self.cli("init", "--profile", "generic")
        self.configure(self.repo, {
            "name": "check", "argv": [sys.executable, "-c", "assert open('sample').read() == 'ready'"],
        }, **extra)
        (self.repo / "sample").write_text("ready")
        (self.repo / ".gitignore").write_text("local.log\n")
        self.git("add", ".")
        self.git("commit", "-m", "Adopt harness")
        tree = Path(self.cli("worktree", "new", "sample-task").strip())
        self.new_task(tree, "sample-task", "Make a change")
        self.cli("task", "status", "sample-task", "in-progress", cwd=tree)
        return tree

    def new_task(self, tree, ident, title):
        """Create the task and commit its brief, as the start skill does."""
        documents = Path(self.cli("task", "new", ident, "--title", title, cwd=tree).strip())
        self.git("add", str(documents), cwd=tree)
        self.git("commit", "-m", f"Brief for {ident}", cwd=tree)
        return documents

    def test_init_preserves_project_data_and_upgrade_only_refreshes_managed_files(self):
        agents = self.repo / "AGENTS.md"
        agents.write_bytes(b"# Custom rules\r\nKeep these.")
        (self.repo / "mix.exs").touch()
        self.cli("init")
        config = self.repo / "harness.json"
        engine = self.repo / ".harness/harness.py"
        self.assertEqual(json.loads(config.read_text())["profile"], "elixir")
        self.assertEqual(engine.read_bytes(), SOURCE.read_bytes())
        modified = b'{"schema": 1, "profile": "elixir", "checks": []}\n'
        config.write_bytes(modified)
        instructions = agents.read_bytes()
        self.assertTrue(instructions.startswith(b"# Custom rules\r\nKeep these."))
        self.cli("init")
        self.assertEqual(agents.read_bytes(), instructions)
        self.assertEqual(config.read_bytes(), modified)
        newer = self.repo.parent / "new-harness.py"
        newer.write_bytes(SOURCE.read_bytes().replace(f'VERSION = "{VERSION}"'.encode(), b'VERSION = "9.0.0"'))
        self.cli("upgrade", source=newer)
        self.assertEqual(engine.read_bytes(), newer.read_bytes())
        self.assertEqual(agents.read_bytes(), instructions)
        self.assertEqual(config.read_bytes(), modified)

    def test_doctor_reports_setup_gaps_and_repeated_init_changes_nothing(self):
        self.assertIn("[engine] .harness/harness.py: missing", self.cli("doctor", code=1))
        self.cli("init", "--profile", "generic")
        self.configure(self.repo, {"name": "check", "argv": [sys.executable, "-c", "pass"]})
        self.git("add", ".")
        self.git("commit", "-m", "Adopt harness")
        self.cli("doctor")
        newer = self.repo.parent / "new-harness.py"
        newer.write_bytes(SOURCE.read_bytes().replace(f'VERSION = "{VERSION}"'.encode(), b'VERSION = "9.0.0"')
                          .replace(b"Never force-push", b"Still never force-push"))
        self.cli("init", source=newer)
        self.assertEqual("", self.git("status", "--porcelain"))
        report = self.cli("doctor", source=newer)
        self.assertIn(f"{VERSION}, outdated", report)
        self.assertIn("managed block: outdated", report)
        (self.repo / "docs/adr/README.md").unlink()
        self.assertIn("docs/adr/README.md: missing", self.cli("doctor", code=1))

    def test_flags_legacy_records_and_unmerged_base(self):
        self.cli("init", "--profile", "generic")
        self.configure(self.repo, {"name": "check", "argv": [sys.executable, "-c", "pass"]})
        for name in ("task.json", "HANDOFF.md"):
            (self.repo / "tasks/old").mkdir(parents=True, exist_ok=True)
            (self.repo / "tasks/old" / name).write_text("{}")
        self.git("add", ".")
        self.git("commit", "-m", "Adopt harness")
        self.assertIn("tasks/old; remove them", self.cli("doctor", code=1))
        self.assertIn("Obsolete committed task records: tasks/old", self.upgrade_with_copy())
        self.git("update-ref", "refs/remotes/origin/main", "main")
        self.git("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main")
        self.git("checkout", "-q", "-b", "side")
        self.git("commit", "-q", "--allow-empty", "-m", "Unmerged")
        self.git("checkout", "-q", "main")
        self.assertIn("side is not merged into origin/main", self.cli("worktree", "new", "stacked", "--base", "side"))

    def upgrade_with_copy(self, code=0):
        newer = self.repo.parent / "copy-harness.py"
        newer.write_bytes(SOURCE.read_bytes())
        return self.cli("upgrade", source=newer, code=code)

    def test_refuses_to_write_through_symlinked_harness_directory(self):
        external = self.repo.parent / "external"
        external.mkdir()
        (self.repo / ".harness").symlink_to(external, target_is_directory=True)
        self.assertIn("symlink", self.cli("init", code=2))
        self.assertFalse((external / "harness.py").exists())

    @unittest.skipUnless(os.name == "posix", "requires symlinks")
    def test_source_repository_runs_through_a_runner_symlink(self):
        (self.repo / "engine").mkdir()
        (self.repo / "engine/harness.py").write_bytes(SOURCE.read_bytes())
        (self.repo / ".harness").mkdir()
        (self.repo / ".harness/harness.py").symlink_to("../engine/harness.py")
        self.configure(self.repo, {"name": "check", "argv": [sys.executable, "-c", "pass"]})
        self.assertIn("source", self.cli("doctor", source=self.repo / ".harness/harness.py"))

    def test_lifecycle_gates_on_fresh_evidence_and_committed_work(self):
        tree = self.setup_task()
        documents = tree / ".harness/tasks/sample-task"
        self.assertEqual("", self.git("status", "--porcelain"))
        self.assertIn("iarekk/sample-task", self.cli("task", "list"))
        self.assertIn("Run verify", self.cli("task", "status", "sample-task", "in-review", cwd=tree, code=2))
        self.cli("verify", "--task", "sample-task", cwd=tree, source=tree / ".harness/harness.py")
        (documents / "HANDOFF.md").write_text("Reviewer notes")
        (tree / "local.log").write_text("Ignored output")
        self.cli("task", "status", "sample-task", "in-review", cwd=tree)
        (tree / "sample").write_text("changed")
        self.assertIn("Commit the task work", self.cli("task", "status", "sample-task", "in-uat", cwd=tree, code=2))
        self.git("commit", "-am", "Change sample", cwd=tree)
        self.assertIn("stale", self.cli("task", "status", "sample-task", "in-uat", cwd=tree, code=2))
        (tree / "sample").write_text("ready")
        self.git("commit", "-am", "Restore sample", cwd=tree)
        self.accept(tree)
        for status in ("ready", "in-pr", "merged"):
            self.cli("task", "status", status, cwd=tree)
        self.assertIn("Not a valid transition", self.cli("task", "status", "in-progress", cwd=tree, code=2))

    def test_task_commands_default_to_current_task_branch(self):
        tree = self.setup_task()
        engine = tree / ".harness/harness.py"
        self.cli("verify", "--task", cwd=tree, source=engine)
        self.assertIn("in-progress -> in-review", self.cli("task", "status", "in-review", cwd=tree, source=engine))
        self.assertIn('"in-review"', self.cli("task", "show", cwd=tree, source=engine))
        self.assertIn("not a task branch", self.cli("task", "status", "ready", code=2))
        self.assertIn("Unknown status", self.cli("task", "status", "sample-task", "finished", cwd=tree, code=2))

    def test_verify_rejects_check_that_mutates_inputs(self):
        tree = self.setup_task()
        self.configure(tree, {
            "name": "mutate", "argv": [sys.executable, "-c", "open('sample', 'w').write('modified')"],
        })
        result = self.cli("verify", "--task", "sample-task", cwd=tree, code=1)
        self.assertIn("inputs changed", result)
        evidence = json.loads((self.repo / ".harness/state/sample-task/evidence.json").read_text())
        self.assertFalse(evidence["passed"])

    def test_failing_rerun_invalidates_old_evidence_even_with_same_inputs(self):
        tree = self.setup_task()
        log = tree / "local.log"
        self.configure(tree, {
            "name": "conditional", "argv": [
                sys.executable, "-c", "import os; assert not os.path.exists('local.log')",
            ],
        })
        self.cli("verify", "--task", "sample-task", cwd=tree)
        log.touch()
        self.cli("verify", "--task", "sample-task", cwd=tree, code=1)
        log.unlink()
        self.assertIn("missing or stale", self.cli("task", "status", "sample-task", "in-review", cwd=tree, code=2))

    def test_verify_needs_real_checks_and_uses_literal_arguments(self):
        self.cli("init", "--profile", "generic")
        self.assertIn("at least one check", self.cli("verify", code=2))
        self.configure(self.repo, {
            "name": "argv", "argv": [sys.executable, "-c", "import sys; assert sys.argv[1] == '* > marker'", "* > marker"],
        })
        self.cli("verify")
        self.assertFalse((self.repo / "marker").exists())

    def test_verify_reports_a_running_check_and_forwards_partial_output(self):
        self.cli("init", "--profile", "generic")
        self.configure(self.repo, {"name": "slow", "argv": [
            sys.executable, "-c", "import sys, time; sys.stdout.write('.'); sys.stdout.flush(); time.sleep(3)",
        ]}, heartbeat_seconds=1)
        proc = subprocess.Popen([sys.executable, str(SOURCE), "verify"], cwd=self.repo,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.addCleanup(proc.kill)
        os.set_blocking(proc.stdout.fileno(), False)
        early = b""
        for _ in range(100):
            early += proc.stdout.read() or b""
            if b"." in early.split(b"\n", 1)[-1]:
                break
            time.sleep(0.05)
        self.assertIsNone(proc.poll(), "the dot should arrive while the check is still running")
        self.assertIn(b".", early.split(b"\n", 1)[-1])
        os.set_blocking(proc.stdout.fileno(), True)
        out, err = proc.communicate(timeout=30)
        self.assertEqual(proc.returncode, 0, (early + out + err).decode())
        beats = re.findall(r"\[slow\] still running: \d+s elapsed, quiet \d+s", err.decode())
        self.assertGreaterEqual(len(beats), 2, err.decode())
        self.assertIn("[slow] PASS", (early + out).decode())

    def test_task_show_reports_progress_and_marks_it_stale_after_verify_dies(self):
        tree = self.setup_task(heartbeat_seconds=1)
        self.configure(tree, {"name": "sleepy", "argv": [
            sys.executable, "-c", "import os, time; open('local.log', 'w').write(str(os.getpid())); time.sleep(30)",
        ]}, heartbeat_seconds=1)
        self.addCleanup(self.stop_recorded_group, tree / "local.log")
        proc = subprocess.Popen([sys.executable, str(SOURCE), "verify", "--task", "sample-task"], cwd=tree,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.addCleanup(proc.kill)
        progress = None
        for _ in range(100):
            progress = json.loads(self.cli("task", "show", "sample-task", cwd=tree))["progress"]
            if progress and (tree / "local.log").exists() and (tree / "local.log").read_text():
                break
            time.sleep(0.05)
        self.assertEqual(progress["check"], "sleepy")
        self.assertFalse(progress["stale"])
        self.assertEqual(set(progress) - {"stale", "heartbeat_seconds"},
                         {"check", "started", "last_output", "last_progress"})
        # The check leads its own process group, so killing verify alone leaves it running; stop it too.
        proc.kill()
        proc.wait()
        self.stop_recorded_group(tree / "local.log")
        time.sleep(3.5)
        progress = json.loads(self.cli("task", "show", "sample-task", cwd=tree))["progress"]
        self.assertEqual(progress["check"], "sleepy")
        self.assertTrue(progress["stale"])

    def stop_recorded_group(self, pidfile):
        """Kill the process group led by the check whose pid starts pidfile, if it recorded one."""
        try:
            pid = int(pidfile.read_text().split()[0])
        except (OSError, ValueError, IndexError):
            return
        try:
            os.killpg(pid, 9) if hasattr(os, "killpg") else os.kill(pid, 9)
        except OSError:
            pass

    def assert_gone(self, pid):
        for _ in range(100):
            try:
                os.kill(pid, 0)
            except ProcessLookupError:
                return
            time.sleep(0.05)
        self.fail(f"process {pid} is still running")

    def test_sigterm_to_verify_stops_the_check_and_clears_progress(self):
        tree = self.setup_task(heartbeat_seconds=1)
        self.configure(tree, {"name": "sleepy", "argv": [
            sys.executable, "-c",
            "import os, subprocess, time; p = subprocess.Popen(['sleep', '30']); "
            "open('local.log', 'w').write(str(os.getpid()) + ' ' + str(p.pid)); time.sleep(30)",
        ]}, heartbeat_seconds=1)
        pidfile = tree / "local.log"
        self.addCleanup(self.stop_recorded_group, pidfile)
        proc = subprocess.Popen([sys.executable, str(SOURCE), "verify", "--task", "sample-task"], cwd=tree,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.addCleanup(proc.kill)
        for _ in range(100):
            if pidfile.exists() and len(pidfile.read_text().split()) == 2:
                break
            time.sleep(0.05)
        check, grandchild = map(int, pidfile.read_text().split())
        proc.terminate()
        self.assertEqual(proc.wait(timeout=10), 128 + 15)
        self.assert_gone(check)
        self.assert_gone(grandchild)
        evidence = json.loads((self.repo / ".harness/state/sample-task/evidence.json").read_text())
        self.assertNotIn("progress", evidence)
        self.assertFalse(evidence["passed"])
        self.assertIsNone(json.loads(self.cli("task", "show", "sample-task", cwd=tree))["progress"])

    def test_timed_out_check_reports_and_leaves_nothing_running(self):
        self.cli("init", "--profile", "generic")
        self.configure(self.repo, {"name": "hang", "timeout_seconds": 1, "argv": [
            sys.executable, "-c",
            "import subprocess, time; p = subprocess.Popen(['sleep', '30']); "
            "open('grandchild.pid', 'w').write(str(p.pid)); print('unflushed'); time.sleep(30)",
        ]})
        result = self.cli("verify", code=1)
        self.assertIn("unflushed", result, "PYTHONUNBUFFERED should surface output before the timeout")
        self.assertRegex(result, r"\[hang\] timed out after 1s: \d+s elapsed, quiet \d+s")
        if hasattr(os, "getloadavg"):
            self.assertRegex(result, r"load \d+\.\d on \d+ CPUs")
        self.assertIn("[hang] FAIL (124)", result)
        pid = int((self.repo / "grandchild.pid").read_text())
        for _ in range(40):
            try:
                os.kill(pid, 0)
            except ProcessLookupError:
                break
            time.sleep(0.05)
        else:
            os.kill(pid, 9)
            self.fail("the grandchild sleep outlived the timed-out check")

    def test_invalid_heartbeat_fails_verify_and_doctor(self):
        self.cli("init", "--profile", "generic")
        for value in (0, -1, 1.5, "30", True):
            self.configure(self.repo, {"name": "check", "argv": [sys.executable, "-c", "pass"]},
                           heartbeat_seconds=value)
            self.assertIn("heartbeat_seconds must be a positive integer", self.cli("verify", code=2))
            self.assertIn("heartbeat_seconds must be a positive integer", self.cli("doctor", code=1))

    def test_worktree_cleanup_keeps_active_work_and_retires_finished_tasks(self):
        tree = self.setup_task(branch="{user}/{id}")
        (tree / "work").write_text("in progress")
        self.assertIn("commit or stash", self.cli("worktree", "new", "another", cwd=tree, code=2).lower())
        self.cli("worktree", "remove", "sample-task", code=2)
        self.assertTrue(tree.is_dir())
        self.git("add", ".", cwd=tree)
        self.git("commit", "-m", "Record work", cwd=tree)
        self.cli("worktree", "remove", "sample-task")
        self.assertFalse(tree.exists())
        self.assertIn("tester/sample-task", self.git("branch", "--list"))
        self.assertIn("in-progress", self.cli("task", "show", "sample-task"))
        orphan = Path(self.cli("worktree", "new", "orphan").strip())
        self.cli("worktree", "remove", "orphan")
        self.assertFalse(orphan.exists())
        for ident, flags in (("dropped", ()), ("kept", ("--keep-record",))):
            tree = Path(self.cli("worktree", "new", ident).strip())
            self.new_task(tree, ident, "Drop it")
            self.cli("task", "status", "abandoned", cwd=tree)
            self.cli("worktree", "remove", ident, *flags)
        self.assertFalse((self.repo / ".harness/state/dropped").exists())
        self.assertNotIn("tester/dropped", self.git("branch", "--list"))
        self.assertIn("abandoned", self.cli("task", "show", "kept"))
        done = Path(self.cli("worktree", "new", "done").strip())
        self.new_task(done, "done", "Done")
        self.cli("task", "status", "abandoned", cwd=done)
        self.cli("worktree", "clean")
        self.assertFalse(done.exists())
        self.assertNotIn("tester/done", self.git("branch", "--list"))
        self.assertEqual(sorted(p.name for p in (self.repo / ".harness/state").iterdir()), ["sample-task"])
        self.assertIn("tester/sample-task", self.git("branch", "--list"))

    def test_documents_live_on_the_task_branch_and_state_in_the_primary_checkout(self):
        self.cli("init", "--profile", "generic")
        self.configure(self.repo, {"name": "check", "argv": [sys.executable, "-c", "pass"]})
        self.git("add", ".")
        self.git("commit", "-m", "Adopt harness")
        tree = Path(self.cli("worktree", "new", "x").strip())
        documents = Path(self.cli("task", "new", "x", "--title", "Do x", cwd=tree).strip())
        self.assertEqual(documents, tree / ".harness/tasks/x")
        for name in ("BRIEF.md", "HANDOFF.md"):
            self.assertTrue((documents / name).is_file())
        self.assertIn("?? .harness/", self.git("status", "--porcelain", cwd=tree))
        self.assertEqual("", self.git("ls-files", ".harness/tasks", cwd=tree))
        self.assertTrue((self.repo / ".harness/state/x/task.json").is_file())
        self.assertFalse((tree / ".harness/state").exists())
        self.assertEqual("", self.git("status", "--porcelain"))
        other = Path(self.cli("worktree", "new", "y").strip())
        self.assertIn("iarekk/x", self.cli("task", "list", cwd=other))
        shown = json.loads(self.cli("task", "show", cwd=tree))
        self.assertEqual((shown["id"], shown["documents"], shown["state"]),
                         ("x", str(documents), str(self.repo / ".harness/state/x")))
        self.assertEqual(json.loads(self.cli("task", "show", "x", cwd=other))["documents"], str(documents))
        self.assertIn("planned -> in-progress", self.cli("task", "status", "in-progress", cwd=tree))
        self.assertIn("already has local state", self.cli("task", "new", "x", "--title", "Again", cwd=other, code=2))

    def test_fingerprint_skips_only_this_tasks_markdown(self):
        tree = self.setup_task()
        documents = tree / ".harness/tasks/sample-task"
        self.cli("verify", "--task", cwd=tree)
        (documents / "HANDOFF.md").write_text("# Handoff\n\nVerified.\n")
        self.git("commit", "-am", "Record handoff", cwd=tree)
        self.cli("task", "status", "in-review", cwd=tree)
        self.cli("task", "status", "in-progress", cwd=tree)
        (documents / "notes.txt").write_text("not a document")
        self.assertIn("stale", self.cli("task", "status", "in-review", cwd=tree, code=2))
        (documents / "notes.txt").unlink()
        (tree / ".harness/tasks/other").mkdir()
        (tree / ".harness/tasks/other/BRIEF.md").write_text("another task's brief")
        self.assertIn("stale", self.cli("task", "status", "in-review", cwd=tree, code=2))

    def test_merged_documents_stay_and_their_id_cannot_be_reused(self):
        tree = self.setup_task()
        self.cli("verify", "--task", cwd=tree)
        self.cli("task", "status", "in-review", cwd=tree)
        self.accept(tree)
        for status in ("ready", "in-pr"):
            self.cli("task", "status", status, cwd=tree)
        self.git("merge", "--squash", "iarekk/sample-task")
        self.git("commit", "-m", "Make a change")
        self.cli("task", "status", "merged", cwd=tree)
        self.assertIn("Deleted task state sample-task", self.cli("worktree", "clean"))
        self.assertFalse((self.repo / ".harness/state/sample-task").exists())
        self.assertIn(".harness/tasks/sample-task/BRIEF.md", self.git("ls-files", ".harness/tasks"))
        again = Path(self.cli("worktree", "new", "again").strip())
        self.assertIn("task ids are permanent",
                      self.cli("task", "new", "sample-task", "--title", "Reuse", cwd=again, code=2))
        self.assertFalse((self.repo / ".harness/state/sample-task").exists())

    def legacy_layout(self, **statuses):
        """A 0.4.0 adoption: tasks/ ignored, records local under .harness/tasks/."""
        self.cli("init", "--profile", "generic")
        self.configure(self.repo, {"name": "check", "argv": [sys.executable, "-c", "pass"]})
        (self.repo / ".harness/.gitignore").write_text("tasks/\n")
        engine = self.repo / ".harness/harness.py"
        engine.write_bytes(SOURCE.read_bytes().replace(f'VERSION = "{VERSION}"'.encode(), b'VERSION = "0.4.0"'))
        self.git("add", ".")
        self.git("commit", "-m", "Adopt harness 0.4.0")
        for ident, status in statuses.items():
            folder = self.repo / ".harness/tasks" / ident
            folder.mkdir(parents=True)
            (folder / "task.json").write_text(json.dumps({"id": ident, "status": status}))
            (folder / "BRIEF.md").write_text("# Brief\n")

    def test_upgrade_moves_finished_records_into_state(self):
        self.legacy_layout(old="merged", dropped="abandoned")
        self.assertIn("Moved local task record old", self.upgrade_with_copy())
        for ident in ("old", "dropped"):
            for name in ("task.json", "BRIEF.md"):
                self.assertTrue((self.repo / ".harness/state" / ident / name).is_file())
        self.assertFalse((self.repo / ".harness/tasks").exists())
        self.assertEqual((self.repo / ".harness/.gitignore").read_text(), "state/\n")
        changed = {line[3:] for line in self.git("status", "--porcelain").splitlines()}
        self.assertEqual(changed, {".harness/.gitignore", ".harness/harness.py"})
        self.cli("doctor")

    def test_upgrade_adds_a_missing_uat_document_and_keeps_an_existing_one(self):
        self.cli("init", "--profile", "generic")
        self.configure(self.repo, {"name": "check", "argv": [sys.executable, "-c", "pass"]})
        uat = self.repo / "docs/UAT.md"
        self.assertIn("No scenarios yet; acceptance is recorded as skipped", uat.read_text())
        uat.unlink()
        self.git("add", ".")
        self.git("commit", "-m", "Adopt an older harness")
        self.assertIn("docs/UAT.md: missing; run init", self.cli("doctor", code=1))
        engine = self.repo / ".harness/harness.py"
        engine.write_bytes(SOURCE.read_bytes().replace(f'VERSION = "{VERSION}"'.encode(), b'VERSION = "0.7.0"'))
        self.assertIn("docs/UAT.md: missing; upgrade adds it", self.cli("doctor"))
        self.assertIn("Added docs/UAT.md", self.upgrade_with_copy())
        self.assertIn("No scenarios yet", uat.read_text())
        self.cli("doctor")
        uat.write_text("# User acceptance\n\nOur scenarios.\n")
        self.assertNotIn("Added docs/UAT.md", self.upgrade_with_copy())
        self.assertEqual(uat.read_text(), "# User acceptance\n\nOur scenarios.\n")
        self.cli("doctor")

    def test_upgrade_refuses_while_a_task_is_active(self):
        self.legacy_layout(old="merged", busy="in-review")
        self.assertIn("active tasks before upgrading: busy", self.upgrade_with_copy(code=2))
        self.assertTrue((self.repo / ".harness/tasks/old/task.json").is_file())
        self.assertFalse((self.repo / ".harness/state").exists())
        self.assertEqual("", self.git("status", "--porcelain"))

    def test_doctor_fails_on_tracked_task_state(self):
        self.cli("init", "--profile", "generic")
        self.configure(self.repo, {"name": "check", "argv": [sys.executable, "-c", "pass"]})
        (self.repo / ".harness/tasks/x").mkdir(parents=True)
        (self.repo / ".harness/tasks/x/task.json").write_text("{}")
        self.git("add", ".")
        self.git("commit", "-m", "Adopt harness")
        self.assertIn("[records] tracked task state: .harness/tasks/x/task.json", self.cli("doctor", code=1))

    def accept(self, tree, *outcome):
        """Move a reviewed task to in-uat and record an acceptance result (default: skipped with a reason)."""
        self.cli("task", "status", "in-uat", cwd=tree)
        return self.cli("task", "uat", *(outcome or ("skipped", "--reason", "no scenarios")), cwd=tree)

    def reach_ready(self, tree, code=0):
        self.cli("verify", "--task", cwd=tree)
        self.cli("task", "status", "in-review", cwd=tree)
        self.accept(tree)
        return self.cli("task", "status", "ready", cwd=tree, code=code)

    def test_acceptance_stage_gates_ready(self):
        tree = self.setup_task()
        state = self.repo / ".harness/state/sample-task"
        self.cli("verify", "--task", cwd=tree)
        self.assertIn("Move sample-task to in-uat", self.cli("task", "uat", "passed", cwd=tree, code=2))
        self.cli("task", "status", "in-review", cwd=tree)
        self.assertIn("Not a valid transition: in-review -> ready",
                      self.cli("task", "status", "ready", cwd=tree, code=2))
        (tree / "notes.txt").write_text("uncommitted")
        self.assertIn("Commit the task work", self.cli("task", "status", "in-uat", cwd=tree, code=2))
        (tree / "notes.txt").unlink()
        self.cli("task", "status", "in-uat", cwd=tree)
        self.assertIsNone(json.loads(self.cli("task", "show", cwd=tree))["acceptance"])
        self.assertIn("Record the acceptance result first", self.cli("task", "status", "ready", cwd=tree, code=2))
        self.assertIn("needs --reason", self.cli("task", "uat", "skipped", cwd=tree, code=2))
        self.assertIn("needs --reason", self.cli("task", "uat", "failed", "--reason", " ", cwd=tree, code=2))
        self.assertFalse((state / "uat.json").exists())
        # An untracked file created during acceptance means it didn't test the reviewed snapshot.
        (tree / "screenshot.png").write_text("artifact in the wrong place")
        self.assertIn("Project inputs changed since verification", self.cli("task", "uat", "passed", cwd=tree, code=2))
        (tree / "screenshot.png").unlink()
        (state / "uat").mkdir()
        (state / "uat/output.log").write_text("artifact in the right place")
        self.cli("task", "uat", "failed", "--reason", "criterion 2 fails", cwd=tree)
        record = json.loads((state / "uat.json").read_text())
        self.assertEqual((record["outcome"], record["reason"], record["engine"]),
                         ("failed", "criterion 2 fails", VERSION))
        self.assertEqual(record["fingerprint"], json.loads((state / "evidence.json").read_text())["fingerprint"])
        self.assertEqual(json.loads(self.cli("task", "show", cwd=tree))["acceptance"],
                         {"outcome": "failed", "reason": "criterion 2 fails", "current": True})
        self.assertIn("Acceptance failed", self.cli("task", "status", "ready", cwd=tree, code=2))
        self.cli("task", "status", "in-progress", cwd=tree)
        self.cli("task", "status", "in-review", cwd=tree)
        self.cli("task", "status", "in-uat", cwd=tree)
        self.cli("task", "uat", "passed", cwd=tree)
        self.assertIsNone(json.loads((state / "uat.json").read_text())["reason"])
        # A committed product change after acceptance makes the result stale.
        (tree / "extra.txt").write_text("a product edit")
        self.git("add", "extra.txt", cwd=tree)
        self.git("commit", "-m", "Edit during acceptance", cwd=tree)
        self.assertFalse(json.loads(self.cli("task", "show", "sample-task"))["acceptance"]["current"])
        self.cli("verify", "--task", cwd=tree)
        self.assertIn("acceptance result is stale", self.cli("task", "status", "ready", cwd=tree, code=2))
        self.git("rm", "-q", "extra.txt", cwd=tree)
        self.git("commit", "-m", "Revert the edit", cwd=tree)
        self.cli("verify", "--task", cwd=tree)
        # The handoff is a task document: recording acceptance in it keeps the result current.
        (tree / ".harness/tasks/sample-task/HANDOFF.md").write_text("# Handoff\n\n## User acceptance\n\nPassed.\n")
        self.git("commit", "-am", "Record acceptance", cwd=tree)
        self.assertEqual(json.loads(self.cli("task", "show", cwd=tree))["acceptance"],
                         {"outcome": "passed", "reason": None, "current": True})
        self.assertIn("in-uat -> ready", self.cli("task", "status", "ready", cwd=tree))

    def test_skipped_acceptance_allows_ready(self):
        tree = self.setup_task()
        self.cli("verify", "--task", cwd=tree)
        self.cli("task", "status", "in-review", cwd=tree)
        self.assertIn("acceptance skipped (no scenarios)", self.accept(tree))
        self.cli("task", "status", "ready", cwd=tree)

    def test_configured_risky_paths_need_a_committed_approval(self):
        tree = self.setup_task(approvals={"migrations": ["db/*"], "secrets": [".harness/*"]})
        brief = tree / ".harness/tasks/sample-task/BRIEF.md"
        self.assertIn("## Risk and approvals\n\nNone.\n", brief.read_text())
        (tree / "notes.txt").write_text("unrelated")
        self.git("add", ".", cwd=tree)
        self.git("commit", "-m", "Unrelated change", cwd=tree)
        self.reach_ready(tree)
        self.cli("task", "status", "in-progress", cwd=tree)
        (tree / "db/nested").mkdir(parents=True)
        (tree / "db/001.sql").write_text("create table t;")
        (tree / "db/nested/002.sql").write_text("drop table t;")
        self.git("add", ".", cwd=tree)
        self.git("commit", "-m", "Add migration", cwd=tree)
        refused = self.reach_ready(tree, code=2)
        self.assertIn("migrations (db/001.sql, db/nested/002.sql)", refused)
        self.assertNotIn("secrets", refused)
        text = brief.read_text()
        outside = "- Approved: migrations by Jane on 2026-01-01"
        brief.write_text(text.replace("## Acceptance criteria\n", f"## Acceptance criteria\n\n{outside}\n")
                         + f"\n## Notes\n\n{outside}\n")
        self.git("commit", "-am", "Approval lines outside the section", cwd=tree)
        self.assertIn("migrations (db/001.sql", self.cli("task", "status", "ready", cwd=tree, code=2))
        self.assertIn("Unknown category unknown-thing; expected one of auth, payments",
                      self.cli("task", "approve", "unknown-thing", "--by", "X", cwd=tree, code=2))
        for by, note in (("Jane\nDoe", ""), ("Jane\u2028Doe", ""), ("Jane\x85Doe", ""), ("Jane", "yes\vgo"),
                         ("Jane", "yes\fgo"), ("Jane", "yes\rgo")):
            self.assertIn("single line", self.cli("task", "approve", "migrations", "--by", by, "--note", note,
                                                  cwd=tree, code=2))
        self.cli("task", "approve", "migrations", "--by", "Jane", cwd=tree)
        today = datetime.date.today().isoformat()
        self.assertIn(f"## Risk and approvals\n\n- Approved: migrations by Jane on {today}\n", brief.read_text())
        self.assertNotIn("None.", brief.read_text())
        self.assertIn("Commit the task work", self.cli("task", "status", "ready", cwd=tree, code=2))
        self.git("commit", "-am", "Approve migrations", cwd=tree)
        self.cli("task", "status", "ready", cwd=tree)
        self.cli("task", "status", "in-pr", cwd=tree)

    def test_branch_cannot_weaken_the_base_approvals_config(self):
        tree = self.setup_task(approvals={"migrations": ["db/*"]})
        check = {"name": "check", "argv": [sys.executable, "-c", "assert open('sample').read() == 'ready'"]}
        self.configure(tree, check)
        (tree / "db").mkdir()
        (tree / "db/001.sql").write_text("create table t;")
        self.git("add", ".", cwd=tree)
        self.git("commit", "-m", "Drop the gate and add a migration", cwd=tree)
        self.assertIn("migrations (db/001.sql)", self.reach_ready(tree, code=2))
        self.cli("task", "status", "in-progress", cwd=tree)
        self.configure(tree, check, approvals={"auth": ["lib/auth/*"]})
        (tree / "lib/auth").mkdir(parents=True)
        (tree / "lib/auth/login.py").write_text("")
        self.git("add", ".", cwd=tree)
        self.git("commit", "-m", "Add an auth rule on the branch", cwd=tree)
        refused = self.reach_ready(tree, code=2)
        self.assertIn("migrations (db/001.sql); auth (lib/auth/login.py)", refused)
        for category in ("migrations", "auth"):
            self.cli("task", "approve", category, "--by", "Jane", cwd=tree)
        self.git("commit", "-am", "Approve", cwd=tree)
        self.cli("task", "status", "ready", cwd=tree)

    def test_invalid_base_approvals_config_adds_no_rules(self):
        tree = self.setup_task(approvals={"migrations": "db/*"})
        self.configure(tree, {"name": "check", "argv": [sys.executable, "-c", "pass"]})
        (tree / "db").mkdir()
        (tree / "db/001.sql").write_text("create table t;")
        self.git("add", ".", cwd=tree)
        self.git("commit", "-m", "Fix config and add a migration", cwd=tree)
        self.reach_ready(tree)

    def test_approve_creates_the_section_and_appends_after_earlier_approvals(self):
        tree = self.setup_task()
        brief = tree / ".harness/tasks/sample-task/BRIEF.md"
        brief.write_text("# Brief\n\n## Goal and scope\n\nDo it.\n")
        self.cli("task", "approve", "auth", "--by", "Jane", "--note", "\"yes, go ahead\"", cwd=tree)
        self.cli("task", "approve", "payments", "--by", "Sam", "--task", "sample-task", cwd=tree)
        today = datetime.date.today().isoformat()
        self.assertEqual(brief.read_text(), "# Brief\n\n## Goal and scope\n\nDo it.\n\n## Risk and approvals\n\n"
                         f"- Approved: auth by Jane on {today}: \"yes, go ahead\"\n"
                         f"- Approved: payments by Sam on {today}\n")
        self.assertIn("not a task branch", self.cli("task", "approve", "auth", "--by", "Jane", code=2))
        brief.write_text("# Brief\n\n## Risk and approvals\n\nNone.\n\n## Design and rollout\n\nX\n")
        self.cli("task", "approve", "secrets", "--by", "Jane", cwd=tree)
        self.assertEqual(brief.read_text(), "# Brief\n\n## Risk and approvals\n\n"
                         f"- Approved: secrets by Jane on {today}\n\n## Design and rollout\n\nX\n")
        brief.write_text("# Brief\n\n## Risk and approvals\n\nNone.\nTouches auth.\n")
        self.cli("task", "approve", "auth", "--by", "Jane", cwd=tree)
        self.assertIn("None.\nTouches auth.\n\n- Approved: auth", brief.read_text())
        brief.write_bytes("# Brief\r\n\r\n## Goal and scope\r\n\r\nDo\u2028it\x85now.\r\n\r\n## Risk and approvals\r\n\r\n"
                          "None.\r\n".encode())
        self.cli("task", "approve", "auth", "--by", "Jane", cwd=tree)
        self.assertEqual(brief.read_bytes(), "# Brief\r\n\r\n## Goal and scope\r\n\r\nDo\u2028it\x85now.\r\n\r\n"
                         f"## Risk and approvals\r\n\n- Approved: auth by Jane on {today}\n".encode())

    def test_unresolvable_recorded_base_falls_back_to_the_default_branch(self):
        self.cli("init", "--profile", "generic")
        self.configure(self.repo, {"name": "check", "argv": [sys.executable, "-c", "pass"]},
                       approvals={"migrations": ["db/*"]})
        self.git("add", ".")
        self.git("commit", "-m", "Adopt harness")
        tree = Path(self.cli("worktree", "new", "based").strip())
        documents = Path(self.cli("task", "new", "based", "--title", "Based", "--base", "gone", cwd=tree).strip())
        self.git("add", str(documents), cwd=tree)
        self.git("commit", "-m", "Brief", cwd=tree)
        self.cli("task", "status", "in-progress", cwd=tree)
        (tree / "db").mkdir()
        (tree / "db/001.sql").write_text("create table t;")
        self.git("add", ".", cwd=tree)
        self.git("commit", "-m", "Add a migration", cwd=tree)
        self.assertIn("Changes since refs/heads/main need a recorded approval in the committed brief: "
                      "migrations (db/001.sql)", self.reach_ready(tree, code=2))
        self.git("branch", "-m", "main", "trunk")
        self.git("config", "init.defaultBranch", "trunk-missing")
        self.assertIn("Cannot find the task's base or the default branch",
                      self.cli("task", "status", "ready", cwd=tree, code=2))

    def test_invalid_approvals_config_fails_verify_and_doctor(self):
        self.cli("init", "--profile", "generic")
        for approvals, message in (({"migrations": "db/*"}, "approvals migrations must be a list"),
                                   ({"migrations": [3]}, "approvals migrations must be a list"),
                                   ({"schema-change": ["db/*"]}, "unknown approvals category schema-change"),
                                   (["db/*"], "approvals must map")):
            self.configure(self.repo, {"name": "check", "argv": [sys.executable, "-c", "pass"]}, approvals=approvals)
            self.assertIn(f"harness.json: {message}", self.cli("verify", code=2))
            self.assertIn(f"[config] harness.json: invalid or missing (harness.json: {message}",
                          self.cli("doctor", code=1))

    def versioned_branch(self, version="1.2.3", scheme=None, files=None):
        """A main commit with a version gate on VERSION, then a feature branch checked out from it."""
        self.cli("init", "--profile", "generic")
        settings = {"files": files or [{"path": "VERSION", "pattern": "^v=(.+)$"}]}
        if scheme:
            settings["scheme"] = scheme
        self.configure(self.repo, {"name": "check", "argv": [sys.executable, "-c", "pass"]}, version=settings)
        (self.repo / "VERSION").write_text(f"v={version}\n")
        self.git("add", ".")
        self.git("commit", "-m", "Adopt harness")
        self.git("checkout", "-q", "-b", "feature")

    def commit(self, files, cwd=None):
        root = cwd or self.repo
        for name, text in files.items():
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            (root / name).write_text(text)
        self.git("add", ".", cwd=root)
        self.git("commit", "-q", "-m", "Change", cwd=root)

    def test_version_check_requires_a_bump_outside_exempt_paths(self):
        self.versioned_branch()
        self.commit({"docs/x.md": "doc", ".harness/tasks/x/BRIEF.md": "brief", "README.md": "readme"})
        self.assertIn("since refs/heads/main; no bump required", self.cli("version", "check"))
        self.assertIn("no bump required", self.cli("version", "check", "--base", "main"))
        self.commit({"src/a": "code"})
        refused = self.cli("version", "check", code=1)
        self.assertIn("Changes since refs/heads/main need a version bump from 1.2.3: src/a", refused)
        self.assertNotIn("docs/x.md", refused)
        self.configure(self.repo, {"name": "check", "argv": [sys.executable, "-c", "pass"]}, version=False)
        self.assertIn("need a version bump from 1.2.3: src/a", self.cli("version", "check", code=1))
        self.git("checkout", "--", "harness.json")
        self.assertIn("Cannot resolve missing", self.cli("version", "check", "--base", "missing", code=2))
        (self.repo / "VERSION").write_text("v=1.2.4\n")
        self.git("commit", "-q", "-am", "Bump")
        self.assertIn("Version 1.2.3 -> 1.2.4 (patch) since main", self.cli("version", "check", "--base", "main"))

    def test_version_steps(self):
        self.versioned_branch()
        self.commit({"src/a": "code"})
        cases = (("1.2.4", 0, "(patch)"), ("1.3.0", 0, "(minor)"),
                 ("1.2.5", 1, "1.2.3 -> 1.2.5 is not a single step; expected one of 2.0.0, 1.3.0, 1.2.4"),
                 ("1.3.1", 1, "not a single step"), ("1.2.2", 1, "not a single step"),
                 ("1.2.4-rc.1", 1, "1.2.4-rc.1 is not a plain semver version"),
                 ("1.2.4+build", 1, "not a plain semver version"),
                 ("2.0.0", 1, "1.2.3 -> 2.0.0 is a major bump; it needs a major-version approval"))
        for new, code, message in cases:
            (self.repo / "VERSION").write_text(f"v={new}\n")
            self.git("commit", "-q", "-am", f"Try {new}")
            self.assertIn(message, self.cli("version", "check", code=code))
        brief = ".harness/tasks/big/BRIEF.md"
        self.commit({brief: "# Brief\n\n- Approved: major-version by Jane on 2026-01-01\n"})
        self.assertIn("major bump", self.cli("version", "check", code=1))
        self.commit({brief: "# Brief\n\n## Risk and approvals\n\n- Approved: auth by Jane on 2026-01-01\n"})
        self.assertIn("major bump", self.cli("version", "check", code=1))
        self.commit({brief: "# Brief\n\n## Risk and approvals\n\n- Approved: major-version by Jane on 2026-01-01\n"})
        self.assertIn("Version 1.2.3 -> 2.0.0 (major)", self.cli("version", "check"))

    def test_version_check_with_pvp(self):
        self.versioned_branch("1.2.3.4", scheme="pvp")
        self.commit({"src/a": "code"})
        cases = (("1.2.4.0", 0, "(minor)"), ("1.2.3.5", 0, "(patch)"), ("1.3.0.0", 1, "is a major bump"),
                 ("2.0.0.0", 1, "is a major bump"), ("1.3.0.1", 1, "not a single step"),
                 ("1.2.4", 1, "1.2.4 is not a plain pvp version"))
        for new, code, message in cases:
            (self.repo / "VERSION").write_text(f"v={new}\n")
            self.git("commit", "-q", "-am", f"Try {new}")
            self.assertIn(message, self.cli("version", "check", code=code))

    def test_version_files_must_agree(self):
        self.versioned_branch(files=[{"path": "VERSION", "pattern": "^v=(.+)$"},
                                     {"path": "pkg/meta.json", "pattern": "\"version\": \"([^\"]+)\""}])
        self.git("checkout", "-q", "main")
        self.commit({"pkg/meta.json": '{"version": "1.2.3"}'})
        self.git("checkout", "-q", "feature")
        self.git("merge", "-q", "--ff-only", "main")
        self.commit({"src/a": "code", "VERSION": "v=1.2.4\n"})
        self.assertIn("Version files disagree at HEAD: VERSION 1.2.4, pkg/meta.json 1.2.3",
                      self.cli("version", "check", code=1))
        self.commit({"pkg/meta.json": '{"name": "x"}'})
        self.assertIn('No version matching "version": "([^"]+)" in pkg/meta.json at HEAD',
                      self.cli("version", "check", code=1))
        self.commit({"pkg/meta.json": '{"version": "1.2.4"}'})
        self.assertIn("Version 1.2.3 -> 1.2.4 (patch)", self.cli("version", "check"))
        self.assertIn("[version] VERSION, pkg/meta.json: 1.2.4 (semver)", self.cli("doctor"))
        (self.repo / "VERSION").write_text("v=1.2.5\n")
        self.assertIn("[version] harness.json version: invalid (Version files disagree in the working tree",
                      self.cli("doctor", code=1))

    def test_version_files_absent_at_the_base_are_skipped(self):
        self.versioned_branch()
        files = [{"path": "VERSION", "pattern": "^v=(.+)$"},
                 {"path": "pkg/meta.json", "pattern": "\"version\": \"([^\"]+)\""}]
        self.configure(self.repo, {"name": "check", "argv": [sys.executable, "-c", "pass"]}, version={"files": files})
        self.commit({"src/a": "code", "pkg/meta.json": '{"version": "1.2.3"}'})
        self.assertIn("need a version bump from 1.2.3", self.cli("version", "check", code=1))
        self.commit({"VERSION": "v=1.2.4\n", "pkg/meta.json": '{"version": "1.2.4"}'})
        self.assertIn("Version 1.2.3 -> 1.2.4 (patch)", self.cli("version", "check"))
        self.commit({"pkg/meta.json": '{"version": "1.2.5"}'})
        self.assertIn("Version files disagree at HEAD", self.cli("version", "check", code=1))

    def test_no_version_file_at_the_base_passes_with_a_note(self):
        self.cli("init", "--profile", "generic")
        self.configure(self.repo, {"name": "check", "argv": [sys.executable, "-c", "pass"]},
                       version={"files": [{"path": "VERSION", "pattern": "^(.+)$"}]})
        self.git("add", ".")
        self.git("commit", "-m", "Adopt harness")
        self.git("checkout", "-q", "-b", "feature")
        self.commit({"src/a": "code"})
        self.assertIn("Cannot read version file VERSION at HEAD", self.cli("version", "check", code=1))
        self.commit({"VERSION": "0.1.0-rc.1\n"})
        self.assertIn("0.1.0-rc.1 is not a plain semver version", self.cli("version", "check", code=1))
        self.commit({"VERSION": "0.1.0\n"})
        self.assertIn("Version 0.1.0; no base version at the merge-base with refs/heads/main",
                      self.cli("version", "check"))

    def test_version_gate_blocks_ready_and_in_pr(self):
        tree = self.setup_task(version={"files": [{"path": "sample", "pattern": "^(r.*)$"}]})
        self.commit({"src/a": "code"}, cwd=tree)
        refused = self.reach_ready(tree, code=2)
        self.assertIn("Changes since refs/heads/main need a version bump from ready: src/a", refused)
        self.assertIn("need a version bump from ready: src/a", self.cli("version", "check", cwd=tree, code=1))

    def test_version_gate_on_ready_passes_with_a_valid_bump(self):
        self.cli("init", "--profile", "generic")
        self.configure(self.repo, {"name": "check", "argv": [sys.executable, "-c", "pass"]},
                       version={"files": [{"path": "VERSION", "pattern": "^(.+)$"}]})
        (self.repo / "VERSION").write_text("0.6.0\n")
        self.git("add", ".")
        self.git("commit", "-m", "Adopt harness")
        tree = Path(self.cli("worktree", "new", "bump").strip())
        self.new_task(tree, "bump", "Bump")
        self.cli("task", "status", "in-progress", cwd=tree)
        self.commit({"src/a": "code"}, cwd=tree)
        self.assertIn("need a version bump from 0.6.0: src/a", self.reach_ready(tree, code=2))
        self.cli("task", "status", "in-progress", cwd=tree)
        self.commit({"VERSION": "0.7.0\n"}, cwd=tree)
        self.reach_ready(tree)
        self.commit({"VERSION": "0.8.0\n"}, cwd=tree)
        self.assertIn("0.6.0 -> 0.8.0 is not a single step",
                      self.cli("task", "status", "in-pr", cwd=tree, code=2))
        self.commit({"VERSION": "0.7.0\n"}, cwd=tree)
        self.cli("task", "status", "in-pr", cwd=tree)

    def test_version_config_validation_and_doctor(self):
        self.cli("init", "--profile", "generic")
        check = {"name": "check", "argv": [sys.executable, "-c", "pass"]}
        self.configure(self.repo, check)
        self.assertIn("[version] harness.json version: not configured", self.cli("doctor"))
        self.assertIn("No version gate configured", self.cli("version", "check"))
        self.configure(self.repo, check, version=False)
        self.assertIn("[version] harness.json version: opted out", self.cli("doctor"))
        self.assertIn("Version gate opted out", self.cli("version", "check"))
        good = {"path": "VERSION", "pattern": "(.+)"}
        for version, message in (
                (True, "version must be false or an object"),
                ({"files": [good], "level": "minor"}, "version must be false or an object"),
                ({}, "version files must be a nonempty list"),
                ({"files": []}, "version files must be a nonempty list"),
                ({"files": ["VERSION"]}, "each version file must be an object"),
                ({"files": [{"path": "../VERSION", "pattern": "(.+)"}]}, "version file path '../VERSION' must be a relative path"),
                ({"files": [{"path": "/VERSION", "pattern": "(.+)"}]}, "version file path '/VERSION' must be a relative path"),
                ({"files": [{"path": "VERSION", "pattern": ".+"}]}, "version pattern for VERSION must have exactly one capture group"),
                ({"files": [{"path": "VERSION", "pattern": "(.)(.)"}]}, "version pattern for VERSION must have exactly one capture group"),
                ({"files": [{"path": "VERSION", "pattern": "(."}]}, "version pattern for VERSION is invalid"),
                ({"files": [{"path": "VERSION", "pattern": 1}]}, "version pattern for VERSION must be a string"),
                ({"files": [good], "scheme": "calver"}, "version scheme must be one of semver, pvp"),
                ({"files": [good], "exempt": "docs/**"}, "version exempt must be a list")):
            self.configure(self.repo, check, version=version)
            self.assertIn(f"harness.json: {message}", self.cli("verify", code=2))
            self.assertIn(f"[config] harness.json: invalid or missing (harness.json: {message}",
                          self.cli("doctor", code=1))
            self.assertIn(f"harness.json: {message}", self.cli("version", "check", code=2))

    def test_custom_exempt_replaces_the_defaults(self):
        self.versioned_branch()
        self.configure(self.repo, {"name": "check", "argv": [sys.executable, "-c", "pass"]},
                       version={"files": [{"path": "VERSION", "pattern": "^v=(.+)$"}], "exempt": ["notes/*"]})
        self.git("commit", "-q", "-am", "Narrow exemptions")
        self.assertIn("need a version bump from 1.2.3: harness.json", self.cli("version", "check", code=1))
        self.git("checkout", "-q", "main")
        self.git("merge", "-q", "--ff-only", "feature")
        self.git("checkout", "-q", "feature")
        self.commit({"notes/deep/a.txt": "x", ".harness/tasks/x/BRIEF.md": "brief", ".harness/tasks/x/HANDOFF.md": "h"})
        self.assertIn("no bump required", self.cli("version", "check"))
        self.commit({"docs/x.md": "doc"})
        self.assertIn("need a version bump from 1.2.3: docs/x.md", self.cli("version", "check", code=1))

    @unittest.skipUnless(os.name == "posix", "requires POSIX executable bits")
    def test_mode_change_invalidates_evidence(self):
        tree = self.setup_task()
        self.cli("verify", "--task", "sample-task", cwd=tree)
        (tree / "sample").chmod(0o755)
        self.assertIn("stale", self.cli("task", "status", "sample-task", "in-review", cwd=tree, code=2))


if __name__ == "__main__":
    unittest.main()
