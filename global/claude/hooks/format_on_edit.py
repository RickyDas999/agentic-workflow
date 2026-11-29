"""PostToolUse hook for Edit and Write: format the file that was just changed.

Uses the project's own formatter only, found next to the project, so it never installs
anything and never formats a project that hasn't chosen a formatter:

- Python (.py): Ruff from .venv/bin/ruff, or backend/.venv/bin/ruff.
- Frontend (.js, .jsx, .ts, .tsx, .css, .json, .md under a folder with node_modules):
  Prettier from the nearest node_modules/.bin/prettier.

Formatting problems never block the agent: this hook always exits 0.
"""

import json
import subprocess
import sys
from pathlib import Path

PRETTIER_SUFFIXES = {".js", ".jsx", ".ts", ".tsx", ".css", ".json", ".md"}
TIMEOUT_SECONDS = 20


def find_upwards(start, relative, stop):
    """Find the nearest file at `relative` from start's folder up to stop.

    Args:
        start: The edited file.
        relative: The path to look for in each folder, such as node_modules/.bin/prettier.
        stop: The project folder; the search goes no higher.

    Returns:
        The path found, or None.
    """
    for folder in [start.parent, *start.parent.parents]:
        candidate = folder / relative
        if candidate.exists():
            return candidate
        if folder == stop:
            break
    return None


def formatter_command(file_path, project):
    """Choose the formatter command for a file, if the project has one.

    Args:
        file_path: The edited file.
        project: The project folder.

    Returns:
        A command as a list of words, or None.
    """
    if file_path.suffix == ".py":
        ruff = find_upwards(file_path, Path(".venv/bin/ruff"), project)
        return [str(ruff), "format", "--quiet", str(file_path)] if ruff else None
    if file_path.suffix in PRETTIER_SUFFIXES:
        prettier = find_upwards(file_path, Path("node_modules/.bin/prettier"), project)
        return [str(prettier), "--write", "--log-level", "warn", str(file_path)] if prettier else None
    return None


def main():
    """Read the hook payload and run the project's formatter on the edited file."""
    try:
        payload = json.load(sys.stdin)
        file_path = Path((payload.get("tool_input") or {})["file_path"])
    except (json.JSONDecodeError, ValueError, KeyError, TypeError):
        return 0
    project = Path(payload.get("cwd") or file_path.parent)
    if not file_path.is_absolute():
        file_path = project / file_path
    if not file_path.is_file():
        return 0
    command = formatter_command(file_path, project)
    if command:
        try:
            subprocess.run(command, timeout=TIMEOUT_SECONDS, check=False, capture_output=True)
        except (OSError, subprocess.TimeoutExpired):
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
