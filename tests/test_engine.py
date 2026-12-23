import json
import os
import re
from pathlib import Path
import subprocess
import sys
import tempfile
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
        self.cli("task", "new", "sample-task", "--title", "Make a change", cwd=tree)
        self.cli("task", "status", "sample-task", "in-progress", cwd=tree)
        return tree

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

    def upgrade_with_copy(self):
        newer = self.repo.parent / "copy-harness.py"
        newer.write_bytes(SOURCE.read_bytes())
        return self.cli("upgrade", source=newer)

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
        records = self.repo / ".harness/tasks/sample-task"
        self.assertEqual("", self.git("status", "--porcelain"))
        self.assertIn("iarekk/sample-task", self.cli("task", "list"))
        self.assertIn("Run verify", self.cli("task", "status", "sample-task", "in-review", cwd=tree, code=2))
        self.cli("verify", "--task", "sample-task", cwd=tree, source=tree / ".harness/harness.py")
        (records / "HANDOFF.md").write_text("Reviewer notes")
        (tree / "local.log").write_text("Ignored output")
        self.cli("task", "status", "sample-task", "in-review", cwd=tree)
        (tree / "sample").write_text("changed")
        self.assertIn("Commit the task work", self.cli("task", "status", "sample-task", "ready", cwd=tree, code=2))
        self.git("commit", "-am", "Change sample", cwd=tree)
        self.assertIn("stale", self.cli("task", "status", "sample-task", "ready", cwd=tree, code=2))
        (tree / "sample").write_text("ready")
        self.git("commit", "-am", "Restore sample", cwd=tree)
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
        evidence = json.loads((self.repo / ".harness/tasks/sample-task/evidence.json").read_text())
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
            self.cli("task", "new", ident, "--title", "Drop it", cwd=tree)
            self.cli("task", "status", "abandoned", cwd=tree)
            self.cli("worktree", "remove", ident, *flags)
        self.assertFalse((self.repo / ".harness/tasks/dropped").exists())
        self.assertNotIn("tester/dropped", self.git("branch", "--list"))
        self.assertIn("abandoned", self.cli("task", "show", "kept"))
        done = Path(self.cli("worktree", "new", "done").strip())
        self.cli("task", "new", "done", "--title", "Done", cwd=done)
        self.cli("task", "status", "abandoned", cwd=done)
        self.cli("worktree", "clean")
        self.assertFalse(done.exists())
        self.assertNotIn("tester/done", self.git("branch", "--list"))
        self.assertEqual(sorted(p.name for p in (self.repo / ".harness/tasks").iterdir()), ["sample-task"])
        self.assertIn("tester/sample-task", self.git("branch", "--list"))

    @unittest.skipUnless(os.name == "posix", "requires POSIX executable bits")
    def test_mode_change_invalidates_evidence(self):
        tree = self.setup_task()
        self.cli("verify", "--task", "sample-task", cwd=tree)
        (tree / "sample").chmod(0o755)
        self.assertIn("stale", self.cli("task", "status", "sample-task", "in-review", cwd=tree, code=2))


if __name__ == "__main__":
    unittest.main()
