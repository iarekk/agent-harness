import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SOURCE = Path(__file__).resolve().parents[1] / "engine" / "harness.py"


class HarnessTest(unittest.TestCase):
    def setUp(self):
        area = tempfile.TemporaryDirectory()
        self.addCleanup(area.cleanup)
        self.repo = Path(area.name).resolve() / "project with spaces"
        self.repo.mkdir()
        self.git("init", "-b", "main")
        self.git("config", "user.name", "Harness Test")
        self.git("config", "user.email", "harness@example.invalid")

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

    def configure(self, root, *entries):
        (root / "harness.json").write_text(json.dumps({"schema": 1, "checks": entries}))

    def setup_task(self):
        self.cli("init", "--profile", "generic")
        self.configure(self.repo, {
            "name": "check", "argv": [sys.executable, "-c", "assert open('sample').read() == 'ready'"],
        })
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
        newer.write_bytes(SOURCE.read_bytes().replace(b'VERSION = "0.1.0"', b'VERSION = "9.0.0"'))
        self.cli("upgrade", source=newer)
        self.assertEqual(engine.read_bytes(), newer.read_bytes())
        self.assertEqual(agents.read_bytes(), instructions)
        self.assertEqual(config.read_bytes(), modified)

    def test_refuses_to_write_through_symlinked_harness_directory(self):
        external = self.repo.parent / "external"
        external.mkdir()
        (self.repo / ".harness").symlink_to(external, target_is_directory=True)
        self.assertIn("symlink", self.cli("init", code=2))
        self.assertFalse((external / "harness.py").exists())

    def test_evidence_tracks_worktree_content_not_task_notes_or_commits(self):
        tree = self.setup_task()
        task = tree / "tasks/sample-task"
        self.assertIn("Run verify", self.cli("task", "status", "sample-task", "in-review", cwd=tree, code=2))
        self.cli("verify", "--task", "sample-task", cwd=tree, source=tree / ".harness/harness.py")
        (task / "HANDOFF.md").write_text("Reviewer notes")
        (tree / "local.log").write_text("Ignored output")
        self.git("add", ".", cwd=tree)
        self.git("commit", "-m", "Record task", cwd=tree)
        self.cli("task", "status", "sample-task", "in-review", cwd=tree)
        extra = tree / "untracked source"
        extra.write_text("new input")
        self.assertIn("stale", self.cli("task", "status", "sample-task", "done", cwd=tree, code=2))
        extra.unlink()
        (tree / "sample").write_text("changed")
        self.assertIn("stale", self.cli("task", "status", "sample-task", "done", cwd=tree, code=2))
        (tree / "sample").write_text("ready")
        self.cli("task", "status", "sample-task", "done", cwd=tree)

    def test_verify_rejects_check_that_mutates_inputs(self):
        tree = self.setup_task()
        self.configure(tree, {
            "name": "mutate", "argv": [sys.executable, "-c", "open('sample', 'w').write('modified')"],
        })
        result = self.cli("verify", "--task", "sample-task", cwd=tree, code=1)
        self.assertIn("inputs changed", result)
        evidence = json.loads((tree / "tasks/sample-task/evidence.json").read_text())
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

    def test_worktree_cleanup_protects_dirty_checkout_and_keeps_branch(self):
        tree = self.setup_task()
        self.assertIn("commit or stash", self.cli("worktree", "new", "another", cwd=tree, code=2).lower())
        self.cli("worktree", "remove", "sample-task", code=2)
        self.assertTrue(tree.is_dir())
        self.git("add", ".", cwd=tree)
        self.git("commit", "-m", "Record work", cwd=tree)
        self.cli("worktree", "remove", "sample-task")
        self.assertFalse(tree.exists())
        self.assertIn("harness/sample-task", self.git("branch", "--list"))

    @unittest.skipUnless(os.name == "posix", "requires POSIX executable bits")
    def test_mode_change_invalidates_evidence(self):
        tree = self.setup_task()
        self.cli("verify", "--task", "sample-task", cwd=tree)
        (tree / "sample").chmod(0o755)
        self.assertIn("stale", self.cli("task", "status", "sample-task", "in-review", cwd=tree, code=2))


if __name__ == "__main__":
    unittest.main()
