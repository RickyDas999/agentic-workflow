"""PreToolUse hook for shell commands: stop risky git pushes, and ask before new dependencies.

- Force pushes and pushes to main or master are denied outright.
- Commands that add a dependency (pip/uv/poetry/npm/yarn/pnpm add or install <package>) are
  sent to Ricky as a permission prompt, because new dependencies always need his approval.
  Installing what the project already declares (npm install, npm ci, uv sync,
  pip install -r ..., pip install -e .) is allowed.

The decision is printed as JSON on stdout, which Claude Code reads. Anything unexpected exits 0
so a broken guardrail never stops all work.
"""

import json
import re
import shlex
import sys

SEGMENT_SPLIT = re.compile(r"&&|\|\||;|\||\n")
PROTECTED_BRANCHES = {"main", "master"}

# Each entry: the words a command starts with, and whether bare use (no package) is safe.
ADD_COMMANDS = [
    (["uv", "add"], False),
    (["poetry", "add"], False),
    (["npm", "add"], False),
    (["yarn", "add"], False),
    (["pnpm", "add"], False),
    (["uv", "pip", "install"], True),
    (["pip", "install"], True),
    (["pip3", "install"], True),
    (["python", "-m", "pip", "install"], True),
    (["python3", "-m", "pip", "install"], True),
    (["npm", "install"], True),
    (["npm", "i"], True),
    (["pnpm", "install"], True),
    (["yarn", "install"], True),
]
# Arguments that install what the project already declares, not a new package.
DECLARED_INSTALL_ARGS = {"-r", "--requirement", "-e", "--editable", ".", "-c", "--constraint"}


def segments(command):
    """Split a shell command into its simple commands, as word lists.

    Args:
        command: The full shell command string.

    Returns:
        A list of word lists, one per simple command.
    """
    result = []
    for part in SEGMENT_SPLIT.split(command):
        try:
            words = shlex.split(part)
        except ValueError:
            words = part.split()
        # Drop leading environment assignments such as `FOO=1 npm install x`.
        while words and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", words[0]):
            words.pop(0)
        if words:
            result.append(words)
    return result


def adds_dependency(words):
    """Decide whether a simple command adds a new package.

    Args:
        words: One simple command as a list of words.

    Returns:
        True when the command installs or adds a package by name.
    """
    for prefix, bare_is_safe in ADD_COMMANDS:
        if words[: len(prefix)] != prefix:
            continue
        args = words[len(prefix):]
        if not bare_is_safe:
            return True
        if any(arg in DECLARED_INSTALL_ARGS for arg in args):
            return False
        packages = [arg for arg in args if not arg.startswith("-")]
        return bool(packages)
    return False


def risky_push(words):
    """Describe why a git push is not allowed, if it isn't.

    Args:
        words: One simple command as a list of words.

    Returns:
        A reason string for a force push or a push to a protected branch, else None.
    """
    if words[:2] != ["git", "push"]:
        return None
    args = words[2:]
    if any(arg in ("-f", "--force") or arg.startswith("--force-with-lease") for arg in args):
        return "force pushes are not allowed"
    for arg in args:
        target = arg.split(":")[-1].removeprefix("refs/heads/").lstrip("+")
        if target in PROTECTED_BRANCHES:
            return f"pushing to {target} is not allowed; push a branch and open a PR"
    return None


def decide(command):
    """Choose what to do with a shell command.

    Args:
        command: The full shell command string.

    Returns:
        A (decision, reason) tuple, where decision is "deny", "ask", or None to allow.
    """
    simple_commands = segments(command)
    for words in simple_commands:
        reason = risky_push(words)
        if reason:
            return "deny", f"Blocked by agentic-workflow: {reason}."
    for words in simple_commands:
        if adds_dependency(words):
            return "ask", (
                "agentic-workflow: this adds a dependency, which needs Ricky's approval. "
                "Check that the package exists, is maintained, and is not newly registered."
            )
    return None, None


def main():
    """Read the hook payload and print a permission decision for risky commands."""
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0
    command = (payload.get("tool_input") or {}).get("command")
    if not isinstance(command, str):
        return 0
    decision, reason = decide(command)
    if decision:
        print(json.dumps({
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": decision,
                "permissionDecisionReason": reason,
            }
        }))
    return 0


if __name__ == "__main__":
    sys.exit(main())
