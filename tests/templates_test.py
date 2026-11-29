"""Checks for the /bootstrap templates.

Every placeholder the templates use is documented in the skill, every template is in the skill's
write table, a filled-in set has no placeholders left, and the filled check script runs.

Usage: python3 tests/templates_test.py
"""

import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent / "global" / "claude" / "skills" / "bootstrap"
TEMPLATES = SKILL_DIR / "templates"
PLACEHOLDER = re.compile(r"\{\{([A-Z_]+)\}\}")
SKILL_TEXT = (SKILL_DIR / "SKILL.md").read_text()


def template_files():
    """List every template file, relative to the templates folder.

    Returns:
        Sorted relative paths as strings.
    """
    return sorted(str(p.relative_to(TEMPLATES)) for p in TEMPLATES.rglob("*") if p.is_file())


def fill(text):
    """Replace every placeholder with a sample value.

    Args:
        text: Template text.

    Returns:
        The text with each {{NAME}} replaced; folders get realistic names.
    """
    samples = {"BACKEND_DIR": "backend", "FRONTEND_DIR": "frontend", "DATE": "2026-01-01"}
    return PLACEHOLDER.sub(lambda m: samples.get(m.group(1), f"sample {m.group(1).lower()}"), text)


class TemplatesTest(unittest.TestCase):
    """The templates and the /bootstrap skill agree, and the filled templates work."""

    def test_every_template_ends_in_tmpl(self):
        """Templates end in .tmpl so agents in the kit don't load them as instructions."""
        for name in template_files():
            self.assertTrue(name.endswith(".tmpl"), name)

    def test_every_template_is_in_the_write_table(self):
        """The skill says where each template goes."""
        for name in template_files():
            self.assertIn(f"`{name}`", SKILL_TEXT, name)

    def test_every_table_entry_has_a_template(self):
        """The skill doesn't mention templates that don't exist."""
        mentioned = set(re.findall(r"`([\w./-]+\.tmpl)`", SKILL_TEXT))
        self.assertEqual(mentioned, set(template_files()))

    def test_placeholders_are_documented(self):
        """Every placeholder used in a template is in the skill's placeholder table, and back."""
        used = {m for name in template_files()
                for m in PLACEHOLDER.findall((TEMPLATES / name).read_text())}
        documented = set(re.findall(r"\| `\{\{([A-Z_]+)\}\}` \|", SKILL_TEXT))
        self.assertEqual(used, documented)

    def test_filled_templates_have_no_placeholders_left(self):
        """Filling every placeholder leaves no {{ behind."""
        for name in template_files():
            self.assertNotIn("{{", fill((TEMPLATES / name).read_text()), name)

    def test_filled_check_script_runs_in_an_empty_project(self):
        """The check script skips parts that don't exist yet and passes."""
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / "scripts" / "check.sh"
            script.parent.mkdir()
            script.write_text(fill((TEMPLATES / "scripts" / "check.sh.tmpl").read_text()))
            os.chmod(script, 0o755)
            result = subprocess.run([str(script)], capture_output=True, text=True, check=False)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("skipped", result.stdout)

    def test_gitignore_keeps_secrets_and_handoffs_out(self):
        """The gitignore covers .env files and the .agentic/ handoff folder."""
        lines = (TEMPLATES / "gitignore.tmpl").read_text().splitlines()
        for line in [".agentic/", ".env", ".env.*", "!.env.example"]:
            self.assertIn(line, lines)

    def test_pr_template_lists_all_merge_gates(self):
        """The PR template has a checkbox for each of the six merge gates."""
        text = (TEMPLATES / ".github" / "pull_request_template.md.tmpl").read_text()
        gates = text.split("## Merge gates", 1)[1].split("\n## ", 1)[0]
        self.assertEqual(gates.count("- [ ]"), 6)

    def test_claude_template_imports_agents(self):
        """The project CLAUDE.md imports AGENTS.md, so both tools share one rule set."""
        self.assertIn("@AGENTS.md", (TEMPLATES / "CLAUDE.md.tmpl").read_text())


if __name__ == "__main__":
    unittest.main()
