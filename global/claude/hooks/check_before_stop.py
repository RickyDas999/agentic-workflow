"""Stop hook: run the project's checks before the agent says it is done.

Opt-in per project: it runs only when the project has an executable `scripts/check.sh`
(the project starter adds one that runs lint, types, and tests). It also skips when nothing
in the working tree has changed, so a question-and-answer session costs nothing.

If the checks fail, exit code 2 keeps the agent working and shows it the end of the output.
`stop_hook_active` is set when the agent is already continuing because of this hook; then the
hook lets it stop, so a check it can't fix never loops.
"""

import json
import subprocess
import sys
from pathlib import Path

TIMEOUT_SECONDS = 300
OUTPUT_TAIL_LINES = 40


def has_changes(project):
    """Report whether the project's git working tree has uncommitted changes.

    Args:
        project: The project folder.

    Returns:
        True when git reports changes; False when clean or when git isn't available.
    """
    try:
        status = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=project, capture_output=True, text=True, timeout=10, check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return status.returncode == 0 and bool(status.stdout.strip())


def main():
    """Read the hook payload and run scripts/check.sh when the agent tries to stop."""
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0
    if payload.get("stop_hook_active"):
        return 0
    project = Path(payload.get("cwd") or ".")
    check = project / "scripts" / "check.sh"
    if not check.is_file() or not has_changes(project):
        return 0
    try:
        result = subprocess.run(
            [str(check)], cwd=project, capture_output=True, text=True,
            timeout=TIMEOUT_SECONDS, check=False,
        )
    except subprocess.TimeoutExpired:
        print(f"agentic-workflow: scripts/check.sh took over {TIMEOUT_SECONDS}s.", file=sys.stderr)
        return 0
    except OSError:
        return 0
    if result.returncode != 0:
        tail = "\n".join((result.stdout + result.stderr).splitlines()[-OUTPUT_TAIL_LINES:])
        print(
            "agentic-workflow: scripts/check.sh failed. Fix the cause before finishing, or "
            f"report why you can't.\n{tail}",
            file=sys.stderr,
        )
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
