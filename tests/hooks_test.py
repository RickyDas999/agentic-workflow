"""Tests for the kit's Claude Code hooks.

Each hook is run as Claude Code runs it: a JSON payload on stdin, and the exit code and output
checked afterwards.

Usage: python3 -m unittest tests/hooks_test.py   (or: python3 tests/hooks_test.py)
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HOOKS = Path(__file__).resolve().parent.parent / "global" / "claude" / "hooks"


def run_hook(name, payload):
    """Run one hook with a payload and return its result.

    Args:
        name: The hook's file name in global/claude/hooks.
        payload: The object to send as JSON on stdin, or a raw string.

    Returns:
        The completed process, with stdout and stderr as text.
    """
    data = payload if isinstance(payload, str) else json.dumps(payload)
    return subprocess.run(
        [sys.executable, str(HOOKS / name)], input=data, capture_output=True, text=True,
        check=False,
    )


def decision(result):
    """Read the permission decision a PreToolUse hook printed.

    Args:
        result: The completed process from run_hook.

    Returns:
        "deny", "ask", or "allow" when nothing was printed.
    """
    if not result.stdout.strip():
        return "allow"
    return json.loads(result.stdout)["hookSpecificOutput"]["permissionDecision"]


class ProtectSecretsTest(unittest.TestCase):
    """protect_secrets.py blocks secret files and allows everything else."""

    def assert_blocked(self, tool_input, blocked=True):
        """Check that a tool call is blocked (exit 2) or allowed (exit 0)."""
        result = run_hook("protect_secrets.py", {"tool_name": "X", "tool_input": tool_input})
        self.assertEqual(result.returncode, 2 if blocked else 0, tool_input)

    def test_blocks_env_files(self):
        """Reading .env or .env.local is blocked."""
        self.assert_blocked({"file_path": "/p/.env"})
        self.assert_blocked({"file_path": "/p/backend/.env.local"})

    def test_allows_env_examples(self):
        """.env.example and .env.sample stay readable."""
        self.assert_blocked({"file_path": "/p/.env.example"}, blocked=False)
        self.assert_blocked({"file_path": "/p/.env.sample"}, blocked=False)

    def test_blocks_keys_and_credentials(self):
        """Private keys and credentials files are blocked."""
        for path in ["server.key", "cert.pem", "id_rsa", "credentials.json", "app.secrets.yaml"]:
            self.assert_blocked({"file_path": path})

    def test_allows_code_about_credentials(self):
        """A source or test file whose name mentions credentials is not a secret."""
        self.assert_blocked({"file_path": "tests/test_credentials.py"}, blocked=False)

    def test_blocks_shell_access_to_secrets(self):
        """Printing or redirecting into a secret file from the shell is blocked."""
        self.assert_blocked({"command": "cat backend/.env | head"})
        self.assert_blocked({"command": "echo KEY=1 >.env"})

    def test_allows_env_example_inside_code(self):
        """Code that names .env.example next to punctuation is not a secret (pilot false positive)."""
        command = "python3 -c \"print({'a': '.env.example'}.get(rel, None))\""
        self.assert_blocked({"command": command}, blocked=False)
        self.assert_blocked({"command": "cat .env.example}.get(rel,"}, blocked=False)

    def test_still_blocks_env_next_to_punctuation(self):
        """Punctuation around a real .env file does not hide it."""
        for command in ["cat .env;", "echo $(cat .env)", "cat '.env.local'"]:
            self.assert_blocked({"command": command})

    def test_allows_ordinary_commands(self):
        """Commands that merely mention env are allowed."""
        self.assert_blocked({"command": "pytest -k env"}, blocked=False)

    def test_bad_payload_is_ignored(self):
        """A payload that isn't JSON never blocks work."""
        self.assertEqual(run_hook("protect_secrets.py", "not json").returncode, 0)


class GuardCommandsTest(unittest.TestCase):
    """guard_commands.py denies risky pushes and asks before new dependencies."""

    def decide(self, command):
        """Return the hook's decision for a shell command."""
        return decision(run_hook("guard_commands.py", {"tool_input": {"command": command}}))

    def test_denies_force_push_and_push_to_main(self):
        """Force pushes and pushes to main or master are denied."""
        for command in ["git push --force", "git push -f origin x", "git push origin main",
                        "git push origin HEAD:master", "git push --force-with-lease"]:
            self.assertEqual(self.decide(command), "deny", command)

    def test_allows_branch_push(self):
        """Pushing a feature branch is allowed."""
        self.assertEqual(self.decide("git push -u origin m4-guardrails"), "allow")

    def test_asks_before_adding_packages(self):
        """Adding a package by name asks Ricky first."""
        for command in ["npm i lodash", "pip install requests", "uv add httpx",
                        "FOO=1 yarn add left-pad", "cd web && pnpm add zod",
                        "python3 -m pip install rich"]:
            self.assertEqual(self.decide(command), "ask", command)

    def test_allows_installing_declared_dependencies(self):
        """Installing what the project already declares runs without a prompt."""
        for command in ["npm install", "npm ci", "uv sync", "pip install -r requirements.txt",
                        "pip install -e '.[dev]'"]:
            self.assertEqual(self.decide(command), "allow", command)


class RoleLimitsTest(unittest.TestCase):
    """role_limits.py keeps each subagent inside the files its role may edit."""

    def exit_code(self, agent_type, file_path):
        """Return the hook's exit code for an edit by a subagent."""
        payload = {"cwd": "/p", "tool_name": "Edit", "tool_input": {"file_path": file_path}}
        if agent_type:
            payload["agent_type"] = agent_type
        return run_hook("role_limits.py", payload).returncode

    def test_read_only_roles_cannot_edit(self):
        """Researcher, reviewer, and auditor edits are blocked."""
        for role in ["researcher", "reviewer", "auditor"]:
            self.assertEqual(self.exit_code(role, "/p/docs/notes.md"), 2, role)

    def test_planner_edits_docs_only(self):
        """The planner may edit docs/ but not code."""
        self.assertEqual(self.exit_code("planner", "/p/docs/current-milestone.md"), 0)
        self.assertEqual(self.exit_code("planner", "/p/src/app.py"), 2)

    def test_test_writer_edits_tests_only(self):
        """The test writer may edit Python and frontend test files but not code."""
        for path in ["/p/tests/test_x.py", "/p/app/x_test.py", "/p/web/src/App.test.tsx",
                     "/p/tests/conftest.py"]:
            self.assertEqual(self.exit_code("test-writer", path), 0, path)
        self.assertEqual(self.exit_code("test-writer", "/p/src/app.py"), 2)

    def test_main_session_and_implementer_are_not_limited(self):
        """Edits outside a limited subagent pass through."""
        self.assertEqual(self.exit_code(None, "/p/src/app.py"), 0)
        self.assertEqual(self.exit_code("implementer", "/p/src/app.py"), 0)


class FormatOnEditTest(unittest.TestCase):
    """format_on_edit.py uses only the project's own formatter and never blocks."""

    def test_without_a_formatter_the_file_is_untouched(self):
        """A project with no Ruff or Prettier keeps the file exactly as written."""
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "app.py"
            source.write_text("x=1\n")
            result = run_hook(
                "format_on_edit.py", {"cwd": tmp, "tool_input": {"file_path": str(source)}}
            )
            self.assertEqual(result.returncode, 0)
            self.assertEqual(source.read_text(), "x=1\n")

    def test_uses_the_projects_ruff(self):
        """A project's .venv/bin/ruff is run on the edited Python file."""
        with tempfile.TemporaryDirectory() as tmp:
            ruff = Path(tmp) / ".venv" / "bin" / "ruff"
            ruff.parent.mkdir(parents=True)
            ruff.write_text('#!/bin/sh\necho "$@" > "$(dirname "$0")/called"\n')
            os.chmod(ruff, 0o755)
            source = Path(tmp) / "app.py"
            source.write_text("x=1\n")
            run_hook("format_on_edit.py", {"cwd": tmp, "tool_input": {"file_path": str(source)}})
            self.assertIn("format", (ruff.parent / "called").read_text())


class CheckBeforeStopTest(unittest.TestCase):
    """check_before_stop.py runs scripts/check.sh only when it should."""

    def setUp(self):
        """Create a git repo with one uncommitted file."""
        self.tmp = tempfile.TemporaryDirectory()
        self.project = Path(self.tmp.name)
        subprocess.run(["git", "init", "-q"], cwd=self.project, check=True)
        (self.project / "app.py").write_text("x = 1\n")

    def tearDown(self):
        """Remove the temporary repo."""
        self.tmp.cleanup()

    def write_check(self, exit_code):
        """Add an executable scripts/check.sh that exits with the given code."""
        check = self.project / "scripts" / "check.sh"
        check.parent.mkdir()
        check.write_text(f"#!/bin/sh\necho check output\nexit {exit_code}\n")
        os.chmod(check, 0o755)

    def stop(self, **extra):
        """Run the Stop hook for the temporary project."""
        return run_hook("check_before_stop.py", {"cwd": str(self.project), **extra})

    def test_no_check_script_lets_the_agent_stop(self):
        """Projects without scripts/check.sh are not affected."""
        self.assertEqual(self.stop().returncode, 0)

    def test_failing_checks_keep_the_agent_working(self):
        """A failing check exits 2 and shows the output."""
        self.write_check(1)
        result = self.stop()
        self.assertEqual(result.returncode, 2)
        self.assertIn("check output", result.stderr)

    def test_passing_checks_let_the_agent_stop(self):
        """A passing check exits 0."""
        self.write_check(0)
        self.assertEqual(self.stop().returncode, 0)

    def test_second_attempt_never_loops(self):
        """When the agent is already continuing because of this hook, it may stop."""
        self.write_check(1)
        self.assertEqual(self.stop(stop_hook_active=True).returncode, 0)


if __name__ == "__main__":
    unittest.main()
