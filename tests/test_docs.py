"""Check that docs/WORKFLOW.md and docs/REFERENCE.md match the engine, skills and agents."""

import argparse
import importlib.util
from pathlib import Path
import re
import shlex
import unittest


ROOT = Path(__file__).resolve().parents[1]
ENGINE_PATH = ROOT / "engine" / "harness.py"
WORKFLOW = ROOT / "docs" / "WORKFLOW.md"
REFERENCE = ROOT / "docs" / "REFERENCE.md"
DECISIONS = ("Approve brief", "Track", "Budget", "Approve high-risk category", "100% budget prompt", "Open a PR", "Merge")
# The "Where you decide" table names the high-risk decision as in the workflow docs.
TABLE_DECISIONS = ("Approve brief", "Track", "Budget", "High-risk approval", "100% budget prompt", "Open a PR", "Merge")
MIN_TROUBLESHOOTING = 6


def load_engine():
    """Import engine/harness.py as a module; its CLI runs only under __main__."""
    spec = importlib.util.spec_from_file_location("harness_engine_for_docs", ENGINE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def command_paths(parser, prefix=()):
    """Every runnable subcommand path, such as "task budget": leaves, plus groups with their own handler."""
    paths = []
    for action in parser._actions:
        if not isinstance(action, argparse._SubParsersAction):
            continue
        for name, sub in action.choices.items():
            path = prefix + (name,)
            nested = any(isinstance(item, argparse._SubParsersAction) for item in sub._actions)
            if not nested or sub.get_default("handler") is not None:
                paths.append(" ".join(path))
            paths.extend(command_paths(sub, path))
    return paths


def section(text, heading):
    """The lines under a "## heading", up to the next level-2 heading."""
    lines = text.splitlines()
    start = lines.index(f"## {heading}") + 1
    end = next((i for i in range(start, len(lines)) if lines[i].startswith("## ")), len(lines))
    return lines[start:end]


def table(lines):
    """(header cells, row cells) of the first Markdown table in the lines; cells are stripped."""
    rows = [line for line in lines if line.startswith("|")]
    cells = [[cell.strip() for cell in row.strip().strip("|").split("|")] for row in rows]
    if len(cells) < 2:
        raise AssertionError("expected a Markdown table")
    return cells[0], cells[2:]


def code_spans(cell):
    return re.findall(r"`([^`]+)`", cell)


def first_column(text, heading):
    _, rows = table(section(text, heading))
    return [span for row in rows for span in code_spans(row[0])]


def mermaid_blocks(text):
    return re.findall(r"^```mermaid\n(.*?)^```$", text, re.MULTILINE | re.DOTALL)


def state_edges(block):
    """The diagram's edges as (source, target) status names, with `state "x" as y` aliases resolved."""
    aliases = dict((alias, name) for name, alias in re.findall(r'^\s*state "([^"]+)" as (\S+)\s*$', block, re.MULTILINE))
    edges = re.findall(r"^\s*(\S+)\s*-->\s*([^\s:]+)", block, re.MULTILINE)
    return {(aliases.get(source, source), aliases.get(target, target)) for source, target in edges}


def describe(edges):
    return ", ".join(f"{source} --> {target}" for source, target in sorted(edges))


class DocsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = load_engine()
        cls.engine_source = ENGINE_PATH.read_text(encoding="utf-8")
        cls.workflow = WORKFLOW.read_text(encoding="utf-8")
        cls.reference = REFERENCE.read_text(encoding="utf-8")
        cls.skills = sorted(path.parent.name for path in (ROOT / "skills").glob("*/SKILL.md"))
        cls.agents = sorted(path.name[: -len(".agent.md")] for path in (ROOT / "agents").glob("*.agent.md"))

    def test_reference_lists_every_command(self):
        engine = set(command_paths(self.engine.parser()))
        for expected in ("task budget", "review patch", "worktree clean", "version check"):
            self.assertIn(expected, engine)
        documented = set(first_column(self.reference, "Commands"))
        missing, extra = sorted(engine - documented), sorted(documented - engine)
        self.assertFalse(missing, f"docs/REFERENCE.md Commands table is missing: {', '.join(missing)}")
        self.assertFalse(extra, f"docs/REFERENCE.md Commands table lists unknown commands: {', '.join(extra)}")

    def test_reference_lists_every_skill_and_agent(self):
        self.assertTrue(self.skills and self.agents)
        for heading, names in (("Skills", self.skills), ("Agents", self.agents)):
            expected = {f"harness:{name}" for name in names}
            documented = set(first_column(self.reference, heading))
            missing, extra = sorted(expected - documented), sorted(documented - expected)
            self.assertFalse(missing, f"docs/REFERENCE.md {heading} table is missing: {', '.join(missing)}")
            self.assertFalse(extra, f"docs/REFERENCE.md {heading} table lists unknown names: {', '.join(extra)}")

    def test_named_skills_and_agents_exist(self):
        known = {f"harness:{name}" for name in self.skills + self.agents}
        for path, text in ((WORKFLOW, self.workflow), (REFERENCE, self.reference)):
            unknown = sorted(set(re.findall(r"harness:[a-z]+", text)) - known)
            self.assertFalse(unknown, f"docs/{path.name} names unknown skills or agents: {', '.join(unknown)}")

    def test_state_diagram_matches_engine(self):
        diagrams = [block for block in mermaid_blocks(self.workflow) if block.lstrip().startswith("stateDiagram-v2")]
        self.assertEqual(len(diagrams), 1, "docs/WORKFLOW.md needs exactly one stateDiagram-v2 block")
        expected = {(old, new) for old, targets in self.engine.NEXT_STATUS.items() for new in targets}
        expected.add(("[*]", "planned"))
        documented = state_edges(diagrams[0])
        missing, extra = expected - documented, documented - expected
        self.assertFalse(missing, f"docs/WORKFLOW.md state diagram is missing: {describe(missing)}")
        self.assertFalse(extra, f"docs/WORKFLOW.md state diagram has edges the engine lacks: {describe(extra)}")

    def test_flowchart_names_roles_and_decisions(self):
        charts = [block for block in mermaid_blocks(self.workflow) if block.lstrip().startswith("flowchart")]
        self.assertEqual(len(charts), 1, "docs/WORKFLOW.md needs exactly one flowchart block")
        for agent in self.agents:
            self.assertIn(f"harness:{agent}", charts[0], f"docs/WORKFLOW.md flowchart is missing harness:{agent}")
        decisions = set(re.findall(r'\{\{"([^"]+)"\}\}', charts[0]))
        missing = [name for name in DECISIONS if name not in decisions]
        self.assertFalse(missing, f"docs/WORKFLOW.md flowchart lacks decision nodes: {', '.join(missing)}")

    def test_where_you_decide_names_a_skill_per_row(self):
        header, rows = table(section(self.workflow, "Where you decide"))
        self.assertEqual(header[:2], ["Decision", "Skill that asks"])
        decisions = [row[0] for row in rows]
        for name in TABLE_DECISIONS:
            self.assertIn(name, decisions, f"docs/WORKFLOW.md Where you decide lacks a row for {name}")
        skills = {f"harness:{name}" for name in self.skills}
        for row in rows:
            asking = code_spans(row[1])
            self.assertTrue(asking and set(asking) <= skills, f"docs/WORKFLOW.md row {row[0]!r} must name asking skills")

    def test_quoted_engine_messages_exist(self):
        header, rows = table(section(self.reference, "Troubleshooting"))
        column = header.index("Engine message")
        self.assertGreaterEqual(len(rows), MIN_TROUBLESHOOTING)
        for row in rows:
            messages = code_spans(row[column])
            self.assertTrue(messages, f"docs/REFERENCE.md troubleshooting row {row[0]!r} quotes no engine message")
            for message in messages:
                self.assertTrue(message in self.engine_source,
                                f"docs/REFERENCE.md quotes an engine message not in engine/harness.py: {message}")

    def test_reference_has_glossary(self):
        terms = [line for line in section(self.reference, "Glossary") if line.startswith("- **")]
        self.assertGreaterEqual(len(terms), 10)

    def test_direct_prompts_embed_the_coordinators_reply_guidance(self):
        coordinator = ROOT / "skills" / "harness" / "SKILL.md"
        opening = "In every user-facing reply and handoff, lead with"
        _, found, rest = coordinator.read_text(encoding="utf-8").partition("\n" + opening)
        self.assertTrue(found, "coordinator reply guidance is missing")
        guidance = found + rest.split("\n\n", 1)[0] + "\n\n"
        prompts = [ROOT / "skills" / name / "SKILL.md" for name in self.skills]
        prompts += [ROOT / "agents" / f"{name}.agent.md" for name in self.agents]
        for path in prompts:
            with self.subTest(prompt=path.relative_to(ROOT)):
                body = path.read_text(encoding="utf-8").split("\n---\n", 1)[1]
                self.assertIn(guidance, body)

    def test_plan_only_close_labels_the_same_slug_it_uses_in_a_copyable_command(self):
        coordinator = (ROOT / "skills" / "harness" / "SKILL.md").read_text(encoding="utf-8")
        for text in (coordinator, self.workflow):
            with self.subTest(document=text.splitlines()[0]):
                proposed = re.search(
                    r"^> Proposed task ID: (\S+) \(placeholder only; not an existing task or reference\)\.$",
                    text, re.MULTILINE,
                )
                command = re.search(r'^> To open it here, say "open it" or run `([^`]+)`\.$', text, re.MULTILINE)
                self.assertIsNotNone(proposed)
                self.assertIsNotNone(command)
                skill, slug, flag, track = shlex.split(command[1])
                self.assertEqual((skill, slug, flag), ("/harness:start", proposed[1], "--track"))
                self.assertIsNotNone(self.engine.SLUG.fullmatch(slug))
                self.engine.parser().parse_args(["task", "new", slug, "--title", "Example", flag, track])
                self.assertIn("> In a new conversation, paste this brief first.", text)

    def test_start_reference_keeps_generic_syntax(self):
        _, skills = table(section(self.reference, "Skills"))
        start = next(row for row in skills if row[0] == "`harness:start`")
        self.assertEqual(code_spans(start[2]), ["/harness:start <id> --track small", "--track feature"])

    def test_open_it_requires_two_read_only_turns_before_final_recheck(self):
        # Guard the prompt contract; docs/UAT.md exercises actual tool calls and writes.
        coordinator = (ROOT / "skills" / "harness" / "SKILL.md").read_text(encoding="utf-8")
        start = (ROOT / "skills" / "start" / "SKILL.md").read_text(encoding="utf-8")
        resume = "\n".join(section(start, "Resume a single-brief proposal"))
        rules, defaults, budget, recheck = re.split(r"(?m)^[123]\. ", resume, maxsplit=3)
        self.assertIn('"Resume a single-brief proposal"', coordinator)
        self.assertIn("confirmation in a later turn", coordinator)
        self.assertIn("no `worktree new`, `task new`", rules)
        self.assertIn("read-only preflight", defaults)
        self.assertIn("end the turn without writes", defaults)
        self.assertIn('another bare "open it" do not count', defaults)
        self.assertIn("end the turn without writes", budget)
        self.assertIn("plain reply", budget)
        self.assertIn("explicit time budget answer", recheck)
        self.assertIn("checked replacement", recheck)
        self.assertIn("unverified, stop without creation", recheck)


if __name__ == "__main__":
    unittest.main()
