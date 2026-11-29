"""PreToolUse hook for Edit and Write: hold each subagent to the files its role may change.

Claude Code includes `agent_type` in the payload when a subagent makes the call. The main
session (no agent_type) and the implementer are not limited here.

- researcher, reviewer, auditor: may not edit anything.
- planner: may edit only files under docs/.
- test-writer: may edit only test files.

Exit code 2 blocks the edit and tells the subagent why. Anything unexpected exits 0.
"""

import json
import re
import sys
from pathlib import PurePosixPath

READ_ONLY_ROLES = {"researcher", "reviewer", "auditor"}
TEST_FILE = re.compile(
    r"(^|/)(tests?|__tests__)/|(^|/)test_[^/]+\.py$|_test\.py$|\.(test|spec)\.[jt]sx?$|(^|/)conftest\.py$"
)


def relative_path(file_path, cwd):
    """Express a file path relative to the project folder, with forward slashes.

    Args:
        file_path: The path from the tool call, absolute or relative.
        cwd: The session's working folder from the payload.

    Returns:
        The relative path, or the path unchanged if it is outside cwd.
    """
    path = PurePosixPath(file_path.replace("\\", "/"))
    if cwd and path.is_absolute():
        try:
            return str(path.relative_to(PurePosixPath(cwd.replace("\\", "/"))))
        except ValueError:
            return str(path)
    return str(path)


def violation(agent_type, path):
    """Explain why a role may not edit a path, if it may not.

    Args:
        agent_type: The subagent's name from the payload.
        path: The file path relative to the project.

    Returns:
        A reason string, or None when the edit is allowed.
    """
    if agent_type in READ_ONLY_ROLES:
        return f"the {agent_type} role is read-only"
    if agent_type == "planner" and not path.startswith("docs/"):
        return "the planner may edit only files under docs/"
    if agent_type == "test-writer" and not TEST_FILE.search(path):
        return "the test writer may edit only test files; report the needed production change"
    return None


def main():
    """Read the hook payload and block edits outside the subagent's role."""
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0
    agent_type = payload.get("agent_type")
    tool_input = payload.get("tool_input") or {}
    file_path = tool_input.get("file_path") or tool_input.get("notebook_path")
    if not agent_type or not isinstance(file_path, str):
        return 0
    reason = violation(agent_type, relative_path(file_path, payload.get("cwd", "")))
    if reason:
        print(f"Blocked by agentic-workflow: {reason} ({file_path}).", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
