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

    def cli(self, *args, cwd=None, code=0, source=SOURCE, env=None):
        result = subprocess.run(
            [sys.executable, str(source), *args], cwd=cwd or self.repo,
            capture_output=True, text=True, env={**os.environ, **env} if env else None,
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

    def test_init_scaffolds_project_rules_only_for_an_absent_agents_file(self):
        agents = self.repo / "AGENTS.md"
        self.cli("init", "--profile", "generic")
        created = agents.read_bytes()
        managed, scaffold = created.split(b"<!-- agent-harness:end -->", 1)
        self.assertIn(b"Keep project-specific rules outside these harness markers", managed)
        self.assertIn(b"`upgrade` preserves outside text while replacing", managed)
        self.assertEqual(scaffold, (
            b"\n\n## Project rules\n\n"
            b"<!-- Add project-specific rules here; link to docs/ARCHITECTURE.md instead of copying its contents. -->\n"
        ))
        self.cli("init")
        self.assertEqual(agents.read_bytes(), created)
        block = managed + b"<!-- agent-harness:end -->"
        for existing in (
            b"",
            b"# Existing instructions\r\nKeep these.",
            b"## Project rules\n\nAn existing rule.\n",
            b"Prefix\r\n" + block + b"\r\n## Project rules\r\nOutside rule.\n",
            block.replace(b"# Agent workflow", b"# My managed workflow") + b"\n",
        ):
            with self.subTest(existing=existing[:40]):
                agents.write_bytes(existing)
                self.cli("init")
                result = agents.read_bytes()
                if b"<!-- agent-harness:begin -->" in existing:
                    self.assertEqual(result, existing)
                else:
                    self.assertTrue(result.startswith(existing))
                    self.assertIn(b"<!-- agent-harness:end -->", result)
                self.assertNotIn(b"<!-- Add project-specific rules here;", result)
                self.assertEqual(result.count(b"\n## Project rules\n"), existing.count(b"\n## Project rules\n"))
                before = {p: p.read_bytes() for p in self.repo.rglob("*")
                          if p.is_file() and ".git" not in p.relative_to(self.repo).parts}
                self.cli("init")
                self.assertEqual(before, {p: p.read_bytes() for p in before})

    def test_upgrade_removes_inside_addition_and_preserves_outside_rules_bytes(self):
        self.cli("init", "--profile", "generic")
        agents = self.repo / "AGENTS.md"
        managed = agents.read_bytes().split(b"<!-- agent-harness:end -->")[0]
        prefix = b"# Project instructions\r\nPrefix rule.\n\r\n"
        suffix = b"\r\n\r\n## Project rules\r\nOutside rule.\nMixed endings.\r\n"
        original = prefix + managed + b"<!-- agent-harness:end -->" + suffix
        agents.write_bytes(original.replace(b"# Agent workflow", b"# Agent workflow\r\nInside-only rule."))
        self.upgrade_with_copy()
        self.assertEqual(agents.read_bytes(), original)
        self.assertNotIn(b"Inside-only rule.", agents.read_bytes())
        self.assertNotIn(b"<!-- Add project-specific rules here;", agents.read_bytes())
        self.upgrade_with_copy()
        self.assertEqual(agents.read_bytes(), original)
        for outside in (b"\r\nNo project-rules section.\n", b""):
            with self.subTest(outside=outside):
                agents.write_bytes(prefix + managed + b"<!-- agent-harness:end -->" + outside)
                self.upgrade_with_copy()
                self.assertEqual(agents.read_bytes(), prefix + managed + b"<!-- agent-harness:end -->" + outside)
                self.assertNotIn(b"\n## Project rules\n", agents.read_bytes())

    def test_init_and_upgrade_refuse_invalid_markers_without_writes(self):
        self.cli("init", "--profile", "generic")
        agents = self.repo / "AGENTS.md"
        for invalid in (
            b"<!-- agent-harness:begin -->",
            b"<!-- agent-harness:end -->",
            b"<!-- agent-harness:end -->\n<!-- agent-harness:begin -->",
            b"<!-- agent-harness:begin -->\n<!-- agent-harness:begin -->\n<!-- agent-harness:end -->",
            b"<!-- agent-harness:begin -->\n<!-- agent-harness:end -->\n<!-- agent-harness:end -->",
        ):
            with self.subTest(invalid=invalid):
                agents.write_bytes(invalid)
                before = {p: p.read_bytes() for p in self.repo.rglob("*")
                          if p.is_file() and ".git" not in p.relative_to(self.repo).parts}
                self.assertIn("invalid harness markers", self.cli("init", code=2))
                self.assertIn("invalid harness markers", self.upgrade_with_copy(code=2))
                self.assertEqual(before, {p: p.read_bytes() for p in before})

    def test_doctor_warns_on_differing_managed_block_without_writing_or_failing(self):
        self.cli("init", "--profile", "generic")
        self.configure(self.repo, {"name": "check", "argv": [sys.executable, "-c", "pass"]})
        agents = self.repo / "AGENTS.md"
        agents.write_bytes(agents.read_bytes().replace(b"# Agent workflow", b"# Agent workflow\nInside-only rule."))
        self.git("add", ".")
        self.git("commit", "-m", "Adopt harness with differing guidance")
        before = {p: p.read_bytes() for p in self.repo.rglob("*")
                  if p.is_file() and ".git" not in p.relative_to(self.repo).parts}
        report = self.cli("doctor")
        self.assertIn("Warning: upgrade replaces the differing managed block", report)
        self.assertIn("move project-specific rules outside the markers first", report)
        self.assertEqual(before, {p: p.read_bytes() for p in before})
        self.assertEqual("", self.git("status", "--porcelain"))
        (self.repo / "docs/adr/README.md").unlink()
        self.assertIn("Warning: upgrade replaces the differing managed block", self.cli("doctor", code=1))

    def test_feedback_draft_location_listing_and_overwrite_refusal_from_subdirectory(self):
        subdir = self.repo / "nested" / "directory"
        subdir.mkdir(parents=True)
        self.assertEqual("", self.cli("feedback", "list", cwd=subdir))
        self.assertEqual("feedback/pending/later.md\n",
                         self.cli("feedback", "new", "later", "--title", "Generic friction", cwd=subdir))
        draft = self.repo / "feedback/pending/later.md"
        self.assertEqual(draft.read_text(), (
            "# Generic friction\n\n## Friction observed\n\n## Reusable improvement\n\n## How to verify it\n"
        ))
        draft.write_text(draft.read_text() + "\nKeep this local detail.\n")
        original = draft.read_bytes()
        self.assertIn("File exists", self.cli("feedback", "new", "later", "--title", "Replacement",
                                            cwd=subdir, code=2))
        self.assertEqual(draft.read_bytes(), original)
        self.cli("feedback", "new", "earlier", "--title", "Another generic friction", cwd=subdir)
        self.assertEqual("feedback/pending/earlier.md\nfeedback/pending/later.md\n",
                         self.cli("feedback", "list", cwd=subdir))
        self.assertFalse((subdir / "feedback").exists())
        self.assertFalse((self.repo / ".gitignore").exists())
        self.assertIn("?? feedback/", self.git("status", "--porcelain"))

    def test_feedback_drafts_stay_in_the_current_linked_worktree(self):
        self.git("commit", "--allow-empty", "-m", "Initial")
        tree = self.repo.parent / "linked"
        self.git("worktree", "add", "-b", "feedback-test", str(tree))
        subdir = tree / "nested"
        subdir.mkdir()
        self.cli("feedback", "new", "primary", "--title", "Primary draft")
        self.assertEqual("", self.cli("feedback", "list", cwd=subdir))
        self.assertEqual("feedback/pending/linked.md\n",
                         self.cli("feedback", "new", "linked", "--title", "Linked draft", cwd=subdir))
        draft = tree / "feedback/pending/linked.md"
        original = draft.read_bytes()
        self.assertIn("File exists", self.cli("feedback", "new", "linked", "--title", "Replacement",
                                            cwd=subdir, code=2))
        self.assertEqual(draft.read_bytes(), original)
        self.assertEqual("feedback/pending/linked.md\n", self.cli("feedback", "list", cwd=subdir))
        self.assertEqual("feedback/pending/primary.md\n", self.cli("feedback", "list"))
        self.assertFalse((self.repo / "feedback/pending/linked.md").exists())
        self.assertFalse((tree / "feedback/pending/primary.md").exists())
        self.assertFalse((tree / ".harness").exists())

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

    def test_worktree_cleanup_skips_checkouts_that_are_not_the_task_worktree(self):
        self.setup_task(branch="{user}/{id}")
        trees = {}
        for ident in ("foreign", "plain", "detached", "other-repo", "done"):
            trees[ident] = Path(self.cli("worktree", "new", ident).strip())
            self.new_task(trees[ident], ident, "Drop it")
            self.cli("task", "status", "abandoned", cwd=trees[ident])
        self.git("switch", "-q", "-c", "someone-else", cwd=trees["foreign"])
        self.git("checkout", "-q", "--detach", cwd=trees["detached"])
        for ident in ("plain", "other-repo"):
            self.git("worktree", "remove", str(trees[ident]))
            trees[ident].mkdir()
        (trees["plain"] / "notes.txt").write_text("not a checkout")
        # A separate repository on the task's branch name, clean, at the task's path.
        self.git("init", "-q", "-b", "tester/other-repo", cwd=trees["other-repo"])
        output = self.cli("worktree", "clean")
        for ident in ("foreign", "plain", "detached", "other-repo"):
            self.assertIn(f"Skipped {ident}: {trees[ident]} is not the task worktree on tester/{ident}", output)
            self.assertTrue(trees[ident].is_dir())
            self.assertTrue((self.repo / ".harness/state" / ident / "task.json").exists())
            self.assertIn(f"tester/{ident}", self.git("branch", "--list"))
        self.assertEqual(self.git("branch", "--show-current", cwd=trees["foreign"]).strip(), "someone-else")
        self.assertEqual(self.git("branch", "--show-current", cwd=trees["detached"]).strip(), "")
        self.assertEqual((trees["plain"] / "notes.txt").read_text(), "not a checkout")
        self.assertFalse(trees["done"].exists())
        self.assertNotIn("tester/done", self.git("branch", "--list"))
        self.assertFalse((self.repo / ".harness/state/done").exists())

    def test_worktree_cleanup_still_skips_a_dirty_task_worktree(self):
        self.setup_task(branch="{user}/{id}")
        dirty = Path(self.cli("worktree", "new", "dirty").strip())
        self.new_task(dirty, "dirty", "Drop it")
        self.cli("task", "status", "abandoned", cwd=dirty)
        (dirty / "unsaved.txt").write_text("work in progress")
        self.assertIn(f"Skipped dirty: {dirty} has uncommitted changes", self.cli("worktree", "clean"))
        self.assertEqual((dirty / "unsaved.txt").read_text(), "work in progress")
        self.assertIn("tester/dirty", self.git("branch", "--list"))
        self.assertTrue((self.repo / ".harness/state/dirty/task.json").exists())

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

    def test_brief_templates_require_proof_and_device_gate_on_both_tracks(self):
        self.cli("init", "--profile", "generic")
        self.git("add", ".")
        self.git("commit", "-m", "Adopt harness")
        for track in ("small", "feature"):
            with self.subTest(track=track):
                ident = f"{track}-proof"
                tree = Path(self.cli("worktree", "new", ident).strip())
                documents = Path(self.cli(
                    "task", "new", ident, "--title", "Proof map", "--track", track,
                    "--time-budget", "30", "--token-budget", "unlimited", cwd=tree,
                ).strip())
                brief = (documents / "BRIEF.md").read_text()
                goal = brief.split("## Goal and scope\n", 1)[1].split("## Acceptance criteria", 1)[0]
                self.assertEqual(goal.strip().splitlines()[0], "- Budget: 30 minutes, unlimited tokens")
                self.assertIn("Device gate: <None or named residual observations requiring a device>", goal)
                for content in ("For each criterion", "proof level", "automated test", "device-only check",
                                "document inspection", "evidence source", "named test",
                                "observation/artifact", "document section", "Prefer automated UI tests"):
                    self.assertIn(content, brief)
                self.assertEqual("## Design and rollout" in brief, track == "feature")
                self.assertIn("## Risk and approvals\n\nNone.", brief)

    def test_upgrade_adds_a_missing_uat_document_and_keeps_an_existing_one(self):
        self.cli("init", "--profile", "generic")
        self.configure(self.repo, {"name": "check", "argv": [sys.executable, "-c", "pass"]})
        uat = self.repo / "docs/UAT.md"
        self.assertIn("No scenarios yet; acceptance is recorded as skipped", uat.read_text())
        starter = uat.read_bytes()
        for prompt in (b"User surfaces:", b"Automated-test references:", b"Dependencies:",
                       b"Step independence:", b"Owner:", b"Maturity:", b"Allowed lighter acceptance:",
                       b"Proof map:", b"Device-only residuals:", b"Device budget:",
                       b"numeric planned actions and dumps", b"numeric action and dump limits",
                       b"including setup and edge/error probes", b"use 0 for no device work",
                       b"Prefer verified-snapshot artifacts", b"Unknown identity does not justify reuse",
                       b"planned/actual actions", b"overruns", b"does not automatically qualify as acceptance"):
            self.assertIn(prompt, starter)
        uat.unlink()
        self.git("add", ".")
        self.git("commit", "-m", "Adopt an older harness")
        self.assertIn("docs/UAT.md: missing; run init", self.cli("doctor", code=1))
        engine = self.repo / ".harness/harness.py"
        engine.write_bytes(SOURCE.read_bytes().replace(f'VERSION = "{VERSION}"'.encode(), b'VERSION = "0.7.0"'))
        self.assertIn("docs/UAT.md: missing; upgrade adds it", self.cli("doctor"))
        self.assertIn("Added docs/UAT.md", self.upgrade_with_copy())
        self.assertEqual(uat.read_bytes(), starter)
        self.cli("doctor")
        existing = b"# User acceptance\r\n\nOur scenarios.\r\nOwner policy: unknown.\n"
        uat.write_bytes(existing)
        self.cli("init")
        self.assertEqual(uat.read_bytes(), existing)
        self.assertNotIn("Added docs/UAT.md", self.upgrade_with_copy())
        self.assertEqual(uat.read_bytes(), existing)
        self.cli("doctor")

    def test_bounded_fix_records_new_aggregate_without_extending_engine_schema(self):
        tree = self.setup_task()
        state = self.repo / ".harness/state/sample-task"
        self.cli("verify", "--task", cwd=tree)
        self.cli("task", "status", "in-review", cwd=tree)
        self.accept(tree, "failed", "--reason", "step 2 command failed")
        previous = json.loads((state / "uat.json").read_text())
        self.cli("task", "status", "in-progress", cwd=tree)
        (tree / "command.txt").write_text("corrected command")
        self.git("add", "command.txt", cwd=tree)
        self.git("commit", "-m", "Correct bounded acceptance command", cwd=tree)
        self.assertIn("Passing evidence is missing or stale",
                      self.cli("task", "status", "in-review", cwd=tree, code=2))
        self.cli("verify", "--task", cwd=tree)
        self.cli("task", "status", "in-review", cwd=tree)
        self.cli("task", "status", "in-uat", cwd=tree)
        self.assertIn("Acceptance failed", self.cli("task", "status", "ready", cwd=tree, code=2))
        handoff = tree / ".harness/tasks/sample-task/HANDOFF.md"
        handoff.write_text("# Handoff\n\n## User acceptance\n\n"
                           "Step 1 carried-forward; step 2 executed; earlier step 2 failed.\n")
        self.git("commit", "-am", "Record workflow ledger", cwd=tree)
        self.cli("task", "uat", "passed", cwd=tree)
        current = json.loads((state / "uat.json").read_text())
        self.assertEqual(set(current), {"outcome", "reason", "fingerprint", "engine"})
        self.assertEqual((current["outcome"], current["reason"], current["engine"]),
                         ("passed", None, VERSION))
        self.assertNotEqual(current["fingerprint"], previous["fingerprint"])
        self.assertEqual(current["fingerprint"], json.loads((state / "evidence.json").read_text())["fingerprint"])
        self.cli("task", "status", "ready", cwd=tree)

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

    def assert_in_pr_refused(self, tree):
        before = self.state().read_bytes()
        message = self.cli("task", "status", "in-pr", cwd=tree, code=2)
        self.assertIn("acceptance result for sample-task is missing or stale", message)
        self.assertIn("return to in-progress and repeat verification, review and acceptance", message)
        self.assertEqual(self.state().read_bytes(), before)
        self.assertEqual(json.loads(before)["status"], "ready")

    def test_acceptance_gates_in_pr(self):
        tree = self.setup_task()
        uat = self.repo / ".harness/state/sample-task/uat.json"
        self.reach_ready(tree)
        accepted = uat.read_bytes()
        uat.unlink()
        self.assert_in_pr_refused(tree)
        for changes in ({"engine": "0.0.1"}, {"outcome": "failed", "reason": "criterion 1 fails"}):
            uat.write_text(json.dumps({**json.loads(accepted), **changes}))
            self.assert_in_pr_refused(tree)
        uat.write_bytes(accepted)
        # Re-verifying a committed product change doesn't refresh acceptance.
        (tree / "extra.txt").write_text("a product edit")
        self.git("add", "extra.txt", cwd=tree)
        self.git("commit", "-m", "Edit after ready", cwd=tree)
        self.cli("verify", "--task", cwd=tree)
        self.assert_in_pr_refused(tree)
        self.cli("task", "status", "in-progress", cwd=tree)
        self.cli("task", "status", "in-review", cwd=tree)
        self.accept(tree, "passed")
        self.cli("task", "status", "ready", cwd=tree)
        # Committing only the task's own documents keeps acceptance current.
        (tree / ".harness/tasks/sample-task/HANDOFF.md").write_text("# Handoff\n\n## User acceptance\n\nPassed.\n")
        self.git("commit", "-am", "Record acceptance", cwd=tree)
        self.assertIn("ready -> in-pr", self.cli("task", "status", "in-pr", cwd=tree))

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

    def state(self, ident="sample-task"):
        return self.repo / ".harness/state" / ident / "task.json"

    def edit_record(self, ident="sample-task", **changes):
        """Rewrite fields of a task record; a value of None removes the field."""
        path = self.state(ident)
        record = json.loads(path.read_text())
        for key, value in changes.items():
            if value is None:
                record.pop(key, None)
            else:
                record[key] = value
        path.write_text(json.dumps(record))

    def assert_utc(self, text):
        moment = datetime.datetime.fromisoformat(text)
        self.assertEqual(moment.utcoffset(), datetime.timedelta(0), text)
        return moment

    def test_task_new_records_budget_and_history(self):
        tree = self.setup_task()
        record = json.loads(self.state().read_text())
        self.assertEqual(record["budget"], {"minutes": None, "tokens": None})
        self.assertEqual([entry["status"] for entry in record["history"]], ["planned", "in-progress"])
        self.assertNotIn("- Budget:", (tree / ".harness/tasks/sample-task/BRIEF.md").read_text())
        demo = Path(self.cli("worktree", "new", "demo").strip())
        for flag, value in (("--time-budget", "0"), ("--token-budget", "-5"), ("--time-budget", "abc"),
                            ("--time-budget", "1.5")):
            self.assertIn("positive integer or unlimited",
                          self.cli("task", "new", "demo", "--title", "Demo", flag, value, cwd=demo, code=2))
            self.assertFalse(self.state("demo").exists())
            self.assertFalse((demo / ".harness/tasks/demo").exists())
        documents = Path(self.cli("task", "new", "demo", "--title", "Demo", "--time-budget", "90", cwd=demo).strip())
        record = json.loads(self.state("demo").read_text())
        self.assertEqual(record["budget"], {"minutes": 90, "tokens": None})
        self.assertEqual([entry["status"] for entry in record["history"]], ["planned"])
        self.assert_utc(record["history"][0]["at"])
        self.assertIn("## Goal and scope\n\n- Budget: 90 minutes, unlimited tokens\n\n"
                      "Device gate: <None or named residual observations requiring a device>.\n\n## Acceptance criteria\n",
                      (documents / "BRIEF.md").read_text())

    def test_handoff_stub_ends_with_time_and_usage_and_filling_it_keeps_evidence_current(self):
        tree = self.setup_task()
        demo = Path(self.cli("worktree", "new", "demo").strip())
        documents = Path(self.cli("task", "new", "demo", "--title", "Demo", cwd=demo).strip())
        self.assertEqual((documents / "HANDOFF.md").read_bytes(),
                         b"# Handoff\n\n## Changes and evidence\n\n## Review and disposition\n\n## User acceptance\n\n"
                         b"## Time and usage\n")
        handoff = tree / ".harness/tasks/sample-task/HANDOFF.md"
        self.assertTrue(handoff.read_text().endswith("## User acceptance\n\n## Time and usage\n"))
        self.cli("verify", "--task", cwd=tree)
        handoff.write_text(handoff.read_text() + "\n- Track: small, 3 acceptance criteria\n- Elapsed: 42 minutes\n"
                           "- Tokens: unknown\n- Budget: unlimited\n- Overruns: none\n")
        self.git("commit", "-am", "Record time and usage", cwd=tree)
        self.cli("task", "status", "in-review", cwd=tree)

    def test_transitions_append_history_and_refusals_do_not(self):
        tree = self.setup_task()
        before = self.state().read_bytes()
        self.assertIn("Not a valid transition", self.cli("task", "status", "ready", cwd=tree, code=2))
        self.assertIn("Run verify", self.cli("task", "status", "in-review", cwd=tree, code=2))
        self.assertEqual(self.state().read_bytes(), before)
        self.cli("task", "status", "abandoned", cwd=tree)
        history = json.loads(self.state().read_text())["history"]
        self.assertEqual([entry["status"] for entry in history], ["planned", "in-progress", "abandoned"])
        times = [self.assert_utc(entry["at"]) for entry in history]
        self.assertEqual(times, sorted(times))

    def test_task_show_sums_active_time_and_compares_it_with_the_time_budget(self):
        tree = self.setup_task()
        history = [{"status": status, "at": f"2026-12-24T{clock}+00:00"} for status, clock in (
            ("planned", "10:00:00"), ("in-progress", "10:05:00"), ("in-review", "10:35:00"),
            ("in-progress", "10:40:00"), ("in-review", "10:50:00"), ("in-uat", "10:55:00"), ("ready", "11:00:00"))]
        for minutes, over in ((50, True), (60, False), (None, None)):
            self.edit_record(history=history, budget={"minutes": minutes, "tokens": 1000})
            shown = json.loads(self.cli("task", "show", cwd=tree))
            self.assertEqual(shown["elapsed_seconds"], 3300)
            self.assertEqual(shown["budget"], {"minutes": minutes, "tokens": 1000})
            if over is None:
                self.assertNotIn("over_time", shown)
            else:
                self.assertIs(shown["over_time"], over)
        # A clock that went backwards counts as zero, not negative.
        self.edit_record(history=[{"status": "in-progress", "at": "2026-12-24T10:05:00+00:00"},
                                  {"status": "in-review", "at": "2026-12-24T10:00:00+00:00"},
                                  {"status": "ready", "at": "2026-12-24T10:10:00+00:00"}])
        self.assertEqual(json.loads(self.cli("task", "show", cwd=tree))["elapsed_seconds"], 600)
        past = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(seconds=120)
        self.edit_record(history=[{"status": "planned", "at": "2026-12-24T10:00:00+00:00"},
                                  {"status": "in-progress", "at": past.isoformat(timespec="seconds")}])
        self.assertGreaterEqual(json.loads(self.cli("task", "show", cwd=tree))["elapsed_seconds"], 120)

    def test_task_budget_rewrites_the_record_and_the_brief_line(self):
        self.cli("init", "--profile", "generic")
        self.configure(self.repo, {"name": "check", "argv": [sys.executable, "-c", "pass"]})
        self.git("add", ".")
        self.git("commit", "-m", "Adopt harness")
        tree = Path(self.cli("worktree", "new", "demo").strip())
        documents = Path(self.cli("task", "new", "demo", "--title", "Demo", "--time-budget", "90", cwd=tree).strip())
        brief = documents / "BRIEF.md"
        out = self.cli("task", "budget", "demo", "--tokens", "200000", cwd=tree)
        self.assertIn("- Budget: 90 minutes, 200000 tokens\nCommit .harness/tasks/demo/BRIEF.md to record the budget",
                      out)
        self.assertEqual(json.loads(self.state("demo").read_text())["budget"], {"minutes": 90, "tokens": 200000})
        self.assertEqual(brief.read_text().count("- Budget:"), 1)
        self.assertIn("## Goal and scope\n\n- Budget: 90 minutes, 200000 tokens\n\n", brief.read_text())
        self.cli("task", "budget", "--time", "unlimited", cwd=tree)
        self.assertIn("- Budget: unlimited time, 200000 tokens\n", brief.read_text())
        self.cli("task", "budget", "demo", "--time", "unlimited", "--tokens", "unlimited", cwd=tree)
        self.assertEqual(json.loads(self.state("demo").read_text())["budget"], {"minutes": None, "tokens": None})
        self.assertIn("## Goal and scope\n\n- Budget: unlimited\n\n", brief.read_text())
        self.assertEqual(brief.read_text().count("- Budget:"), 1)
        # A coordinator rewrite drops the line; it comes back first in the section, the rest unchanged.
        rewritten = ("# Brief\r\n\r\n## Goal and scope\r\n\r\nShip\u2028it.\r\n\r\n## Notes\n\n- Budget: hand-written\n"
                     "\n## Goal and scope\n\nSecond heading.")
        brief.write_bytes(rewritten.encode())
        self.cli("task", "budget", "--time", "45", cwd=tree)
        self.assertEqual(brief.read_bytes(), rewritten.replace(
            "## Goal and scope\r\n", "## Goal and scope\r\n\n- Budget: 45 minutes, unlimited tokens\n", 1).encode())
        self.cli("task", "budget", "--tokens", "7", cwd=tree)
        self.assertEqual(brief.read_bytes(), rewritten.replace(
            "## Goal and scope\r\n", "## Goal and scope\r\n\n- Budget: 45 minutes, 7 tokens\n", 1).encode())
        brief.write_text("# Brief\n\n## Goal and scope\nDo it.\n")
        self.cli("task", "budget", "--time", "5", cwd=tree)
        self.assertEqual(brief.read_text(), "# Brief\n\n## Goal and scope\n\n- Budget: 5 minutes, 7 tokens\n\nDo it.\n")
        # Refusals exit 2 and change neither file.
        before = (self.state("demo").read_bytes(), brief.read_bytes())
        for args, message in ((["--time", "0"], "positive integer"), (["--tokens", "-5"], "positive integer"),
                              (["--time", "abc"], "positive integer"), ([], "Give --time, --tokens, or both")):
            self.assertIn(message, self.cli("task", "budget", "demo", *args, cwd=tree, code=2))
        self.assertIn("Switch to the task worktree", self.cli("task", "budget", "demo", "--time", "9", code=2))
        self.assertEqual((self.state("demo").read_bytes(), brief.read_bytes()), before)
        brief.write_text("# Brief\n\n## Goal\n\nDo it.\n")
        before = (self.state("demo").read_bytes(), brief.read_bytes())
        self.assertIn("no ## Goal and scope heading", self.cli("task", "budget", "--time", "9", cwd=tree, code=2))
        self.assertEqual((self.state("demo").read_bytes(), brief.read_bytes()), before)

    def test_budgets_never_block_and_budget_edits_keep_evidence_current(self):
        tree = self.setup_task()
        self.cli("task", "budget", "--time", "1", cwd=tree)
        past = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(minutes=10)
        history = json.loads(self.state().read_text())["history"]
        history[-1]["at"] = past.isoformat(timespec="seconds")
        self.edit_record(history=history)
        self.assertIs(json.loads(self.cli("task", "show", cwd=tree))["over_time"], True)
        self.cli("verify", "--task", cwd=tree)
        self.cli("task", "budget", "--tokens", "500", cwd=tree)
        self.cli("task", "status", "in-review", cwd=tree)
        self.git("commit", "-am", "Record the budget", cwd=tree)
        self.accept(tree)
        self.cli("task", "status", "ready", cwd=tree)
        self.cli("task", "status", "in-pr", cwd=tree)
        self.assertIs(json.loads(self.cli("task", "show", cwd=tree))["over_time"], True)

    def test_records_from_older_engines_and_malformed_records(self):
        tree = self.setup_task()
        self.edit_record(history=None, budget=None)
        self.assertIn("sample-task\tin-progress", self.cli("task", "list"))
        shown = json.loads(self.cli("task", "show", cwd=tree))
        self.assertIsNone(shown["elapsed_seconds"])
        self.assertEqual(shown["budget"], {"minutes": None, "tokens": None})
        self.assertNotIn("over_time", shown)
        # A time budget on a record without history can't be compared: over_time is null, not false.
        self.cli("task", "budget", "--time", "5", cwd=tree)
        shown = json.loads(self.cli("task", "show", cwd=tree))
        self.assertIsNone(shown["elapsed_seconds"])
        self.assertIn("over_time", shown)
        self.assertIsNone(shown["over_time"])
        self.edit_record(budget=None)
        self.cli("task", "status", "abandoned", cwd=tree)
        record = json.loads(self.state().read_text())
        self.assertEqual([entry["status"] for entry in record["history"]], ["abandoned"])
        self.assertNotIn("budget", record)
        good = record["history"]
        for change in ({"history": {}}, {"history": ["planned"]}, {"history": [{"status": "done", "at": good[0]["at"]}]},
                       {"history": [{"status": ["planned"], "at": good[0]["at"]}]},
                       {"history": [{"status": "planned", "at": "yesterday"}]},
                       {"history": [{"status": "planned", "at": "2026-12-24T10:00:00"}]},
                       {"history": [{"status": "planned"}]}, {"budget": {}},
                       {"budget": {"minutes": 0, "tokens": None}}, {"budget": {"minutes": None, "tokens": -1}},
                       {"budget": {"minutes": "90", "tokens": None}}, {"budget": {"minutes": True, "tokens": None}},
                       {"budget": {"minutes": 90}}, {"budget": [90, None]}):
            self.edit_record(**{"history": good, **change})
            self.assertIn("Invalid task record for sample-task", self.cli("task", "show", "sample-task", code=2))
            self.assertIn("Invalid task record for sample-task", self.cli("task", "list", code=2))
            self.edit_record(budget=None)

    def raw_git(self, *args, cwd):
        return subprocess.run(["git", *args], cwd=cwd, capture_output=True, check=True).stdout

    def repository_snapshot(self, tree):
        """What review patch must leave byte for byte: Git's view of the worktree, refs, and every file on disk."""
        views = [self.raw_git(*args, cwd=tree) for args in (
            ("diff", "--cached"), ("diff",), ("status", "--porcelain=v1", "-z", "--untracked-files=all"),
            ("rev-parse", "HEAD"), ("branch", "--show-current"), ("stash", "list"), ("for-each-ref",))]
        files = sorted(str(path.relative_to(self.repo.parent)) for root in (tree, self.repo / ".git")
                       for path in root.rglob("*") if not path.name.endswith(".lock"))
        return views, files

    def review_patch(self, tree, *args, code=0):
        """Run review patch with a private TMPDIR and check it leaves no temporary files behind."""
        scratch = Path(tempfile.mkdtemp(dir=self.repo.parent, prefix="tmp-"))
        output = self.cli("review", "patch", *args, cwd=tree, code=code, env={"TMPDIR": str(scratch)})
        self.assertEqual([], list(scratch.iterdir()))
        scratch.rmdir()
        return output

    def patch_path(self, ident="sample-task"):
        return self.repo / ".harness/state" / ident / "review.patch"

    def apply_at(self, tree, patch, name):
        """A detached worktree at the merge-base with main, with the patch applied to its index and files."""
        fork = self.git("merge-base", "main", "HEAD", cwd=tree).strip()
        replay = self.repo.parent / name
        self.git("worktree", "add", "-q", "--detach", str(replay), fork)
        self.git("apply", "--index", str(patch), cwd=replay)
        return replay

    def assert_same_files(self, tree, replay, included):
        tracked = set(self.git("ls-files", "-z", cwd=tree).split("\0")) - {""}
        replayed = set(self.git("ls-files", "-z", cwd=replay).split("\0")) - {""}
        self.assertEqual(tracked | set(included), replayed)
        for name in replayed:
            self.assertEqual((tree / name).read_bytes(), (replay / name).read_bytes(), name)
            self.assertEqual((tree / name).stat().st_mode & 0o111, (replay / name).stat().st_mode & 0o111, name)

    def review_project(self):
        """A task worktree with every kind of change against main, plus untracked and ignored files."""
        for name in ("old.txt", "run.sh", "staged.txt", "unstaged.txt", "both.txt"):
            (self.repo / name).write_text(f"{name} at base\n")
        tree = self.setup_task()
        (self.repo / "after-fork.txt").write_text("only on main\n")
        self.git("add", "after-fork.txt")
        self.git("commit", "-q", "-m", "Main moves on")
        (tree / "sample").write_text("committed change\n")
        self.git("rm", "-q", "old.txt", cwd=tree)
        (tree / "run.sh").chmod(0o755)
        self.git("commit", "-q", "-am", "Committed change", cwd=tree)
        (tree / "staged.txt").write_text("staged only\n")
        (tree / "both.txt").write_text("staged version\n")
        (tree / "added.txt").write_text("staged new file\n")
        self.git("add", "staged.txt", "both.txt", "added.txt", cwd=tree)
        (tree / "both.txt").write_text("working-tree version\n")
        (tree / "unstaged.txt").write_text("unstaged change\n")
        (tree / "new.txt").write_text("new file\n")
        (tree / "newdir").mkdir()
        (tree / "newdir/a.txt").write_text("a\n")
        (tree / "newdir/b c.txt").write_text("b c\n")
        (tree / "stray.txt").write_text("scratch\n")
        (tree / "local.log").write_text("ignored\n")
        return tree

    def test_review_patch_holds_the_whole_change_and_leaves_the_repository_untouched(self):
        tree = self.review_project()
        junk = self.repo.parent / "junk-diff"
        junk.write_text("#!/bin/sh\necho junk\n")
        junk.chmod(0o755)
        for key, value in (("diff.noprefix", "true"), ("color.ui", "always"), ("diff.external", str(junk)),
                           ("diff.renames", "copies"), ("diff.mnemonicPrefix", "true"), ("diff.context", "0")):
            self.git("config", key, value)
        before = self.repository_snapshot(tree)
        output = self.review_patch(tree, "--include", "new.txt", "--include", "newdir")
        self.assertEqual(before, self.repository_snapshot(tree))
        lines = output.splitlines()
        patch = self.patch_path()
        self.assertEqual(lines[0], str(patch))
        fork = self.git("merge-base", "main", "HEAD", cwd=tree).strip()
        short = self.git("rev-parse", "--short", fork).strip()
        self.assertEqual(lines[1], f"Base: refs/heads/main ({short})")
        for line in ("M sample", "D old.txt", "M run.sh (mode 100644 -> 100755)", "M staged.txt", "M unstaged.txt",
                     "M both.txt", "A added.txt", "A new.txt", "A newdir/a.txt", "A newdir/b c.txt"):
            self.assertIn(line, lines)
        data = patch.read_bytes()
        self.assertIn(f"Size: {len(data)} bytes, {len(data.splitlines())} lines", lines)
        self.assertEqual(lines[-2:], ["Untracked, not included:", "  stray.txt"])
        self.assertNotIn("local.log", output)
        text = data.decode()
        self.assertIn("diff --git a/both.txt b/both.txt", text)
        self.assertIn("+working-tree version", text)
        self.assertNotIn("staged version", text)
        self.assertNotIn("after-fork", text)
        self.assertNotIn("junk", text)
        self.assertNotIn("\x1b[", text)
        self.assertIn("new mode 100755", text)
        self.assertNotIn("stray", text)
        replay = self.apply_at(tree, patch, "replay")
        self.assert_same_files(tree, replay, ["new.txt", "newdir/a.txt", "newdir/b c.txt"])
        # A second run replaces the patch; with nothing left out the list says none.
        (tree / "stray.txt").unlink()
        output = self.review_patch(tree)
        self.assertIn("Untracked, not included:\n  new.txt\n  newdir/a.txt\n  newdir/b c.txt\n", output)
        self.assertNotIn(b"new.txt", patch.read_bytes())
        self.assertIn("Untracked, not included: none",
                      self.review_patch(tree, "--include", "new.txt", "--include", "newdir/a.txt",
                                        "--include", "newdir/b c.txt"))

    def test_review_patch_keeps_three_lines_of_context_whatever_diff_context_says(self):
        (self.repo / "long.txt").write_text("".join(f"line {n}\n" for n in range(1, 21)))
        tree = self.setup_task()
        (tree / "long.txt").write_text("".join(f"line {n}\n" if n != 10 else "changed\n" for n in range(1, 21)))
        for context in ("0", "10"):
            self.git("config", "diff.context", context)
            self.review_patch(tree)
            patch = self.patch_path()
            self.assertIn("@@ -7,7 +7,7 @@", patch.read_text())
            replay = self.apply_at(tree, patch, f"replay-{context}")
            self.assert_same_files(tree, replay, [])

    def test_review_patch_marks_binary_files_and_carries_them_with_binary(self):
        (self.repo / "image.bin").write_bytes(bytes(range(256)))
        tree = self.setup_task()
        (tree / "image.bin").write_bytes(bytes(reversed(range(256))))
        (tree / "blob.bin").write_bytes(b"\0\1\2new binary")
        output = self.review_patch(tree, "--include", "blob.bin")
        self.assertIn("M image.bin (binary)", output)
        self.assertIn("A blob.bin (binary)", output)
        self.assertIn("content is not in the patch; rerun with --binary", output)
        self.assertIn(b"Binary files a/image.bin and b/image.bin differ", self.patch_path().read_bytes())
        output = self.review_patch(tree, "--include", "blob.bin", "--binary")
        self.assertNotIn("--binary", output)
        self.assertIn(b"GIT binary patch", self.patch_path().read_bytes())
        replay = self.apply_at(tree, self.patch_path(), "replay")
        self.assert_same_files(tree, replay, ["blob.bin"])

    def test_review_patch_base_selection_and_refusals_keep_the_previous_patch(self):
        tree = self.review_project()
        patch = self.patch_path()
        self.assertIn("Cannot resolve nope", self.review_patch(tree, "--base", "nope", code=2))
        self.assertFalse(patch.exists())
        (self.repo.parent / "outside.txt").write_text("outside\n")
        before = self.repository_snapshot(tree)
        for path, message in (("missing.txt", "it does not exist"), ("local.log", "Git ignores it"),
                              ("../outside.txt", "it is outside the repository")):
            self.assertIn(f"Cannot include {path}: {message}", self.review_patch(tree, "--include", path, code=2))
            self.assertFalse(patch.exists())
        self.assertEqual(before, self.repository_snapshot(tree))
        self.assertIn("Base: refs/heads/main", self.review_patch(tree))
        kept = patch.read_bytes()
        self.assertIn("Cannot include missing.txt", self.review_patch(tree, "--include", "missing.txt", code=2))
        self.assertIn("Cannot resolve nope", self.review_patch(tree, "--base", "nope", code=2))
        self.assertEqual(kept, patch.read_bytes())
        self.git("stash", "-u", cwd=tree)
        self.assertIn("No changes against HEAD", self.review_patch(tree, "--base", "HEAD"))
        self.assertEqual(b"", patch.read_bytes())
        self.assertIn("Base: main (", self.review_patch(tree, "--base", "main"))
        kept = patch.read_bytes()
        self.git("branch", "-m", "main", "trunk")
        self.git("config", "init.defaultBranch", "trunk-missing")
        self.assertIn("pass --base", self.review_patch(tree, code=2))
        self.assertEqual(kept, patch.read_bytes())

    def test_review_patch_resolves_includes_from_a_subdirectory(self):
        tree = self.setup_task()
        (tree / "sub").mkdir()
        (tree / "sub/x.txt").write_text("x\n")
        (tree / "top.txt").write_text("top\n")
        output = self.review_patch(tree / "sub", "--include", "x.txt", "--include", "../top.txt")
        self.assertIn("A sub/x.txt", output.splitlines())
        self.assertIn("A top.txt", output.splitlines())
        self.assertIn("Untracked, not included: none", output)

    def test_review_patch_starts_from_head_without_a_worktree_index(self):
        tree = self.setup_task()
        (tree / "sample").write_text("changed")
        index = Path(self.git("rev-parse", "--git-path", "index", cwd=tree).strip())
        index = index if index.is_absolute() else tree / index
        index.unlink()
        output = self.review_patch(tree)
        lines = output.splitlines()
        self.assertIn("M sample", lines)
        self.assertIn("A .harness/tasks/sample-task/BRIEF.md", lines)
        self.assertNotIn("D ", output)
        self.assertNotIn("harness.json", output)
        self.assertFalse(index.exists())

    def test_review_patch_sees_racily_clean_files(self):
        tree = self.setup_task()
        self.git("config", "core.trustctime", "false")
        sample, index = tree / "sample", Path(self.git("rev-parse", "--git-path", "index", cwd=tree).strip())
        index = index if index.is_absolute() else tree / index
        old = sample.stat()
        sample.write_text("other")
        # Same size and mtime as the index entry, written in the index's own timestamp: only Git's racy check,
        # which compares entry mtimes with the index file's mtime, can see the change.
        os.utime(sample, ns=(old.st_atime_ns, old.st_mtime_ns))
        os.utime(index, ns=(old.st_atime_ns, old.st_mtime_ns))
        self.assertIn("sample", self.git("diff", "--name-only", cwd=tree))
        self.assertIn("M sample", self.review_patch(tree))

    def test_review_patch_needs_the_task_worktree_and_keeps_evidence_current(self):
        tree = self.setup_task()
        self.assertIn("is not a task branch", self.review_patch(self.repo, code=2))
        other = Path(self.cli("worktree", "new", "other").strip())
        self.new_task(other, "other", "Another task")
        self.assertIn("Switch to the task worktree on iarekk/sample-task",
                      self.review_patch(other, "--task", "sample-task", code=2))
        self.cli("verify", "--task", cwd=tree)
        self.assertIn("A .harness/tasks/sample-task/BRIEF.md", self.review_patch(tree))
        self.assertTrue(self.patch_path().exists())
        self.cli("task", "status", "in-review", cwd=tree)


if __name__ == "__main__":
    unittest.main()
