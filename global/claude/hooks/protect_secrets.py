"""PreToolUse hook: stop agents from reading, editing, or printing secret files.

Claude Code sends the tool call as JSON on stdin. Exit code 2 blocks the call and shows the
message on stderr to Claude, so it can choose another way. Any other problem exits 0, because a
guardrail that crashes should not stop all work.

Blocked: .env and .env.* files (except .env.example and .env.sample), private keys (*.pem,
*.key, id_rsa, id_ed25519), credentials files, and secrets.json/yaml/toml files.
"""

import json
import re
import shlex
import sys
from pathlib import PurePath

ALLOWED_ENV_FILES = {".env.example", ".env.sample", ".env.template"}
PATH_RUN = re.compile(r"[\w.~/@+-]+")
SECRET_NAMES = re.compile(
    r"^(\.env(\..+)?|.+\.pem|.+\.key|id_rsa.*|id_ed25519.*"
    r"|credentials(\.(json|ya?ml|toml|csv))?|.*secrets?\.(json|ya?ml|toml))$",
    re.IGNORECASE,
)


def is_secret_path(path):
    """Decide whether a path points at a file agents must not touch.

    Args:
        path: A file path or shell word.

    Returns:
        True when the file name looks like a secret.
    """
    name = PurePath(path.strip("'\"")).name
    if name in ALLOWED_ENV_FILES:
        return False
    return bool(SECRET_NAMES.match(name))


def paths_in(tool_input):
    """Collect every path-like value in a tool call's input.

    Args:
        tool_input: The tool_input object from the hook payload.

    Returns:
        A list of strings to check: file paths, plus each word of a shell command.
    """
    paths = [
        value
        for key in ("file_path", "path", "notebook_path")
        if isinstance(value := tool_input.get(key), str)
    ]
    command = tool_input.get("command")
    if isinstance(command, str):
        try:
            words = shlex.split(command)
        except ValueError:
            words = command.split()
        # Keep only path-like runs inside each word, so punctuation around a name (`>.env`,
        # `$(cat .env)`, `'.env.example'}.get(`) neither hides a secret nor invents one.
        for word in words:
            paths.extend(PATH_RUN.findall(word))
    return paths


def main():
    """Read the hook payload and block the call if it touches a secret file."""
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0
    tool_input = payload.get("tool_input") or {}
    blocked = sorted({p for p in paths_in(tool_input) if p and is_secret_path(p)})
    if blocked:
        print(
            f"Blocked by agentic-workflow: {', '.join(blocked)} looks like a secret file. "
            "Agents never read or change secrets. Use .env.example for structure, and ask "
            "Ricky if a secret value is really needed.",
            file=sys.stderr,
        )
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
