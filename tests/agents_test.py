"""Consistency checks for the kit's agent files.

Checks that every Claude subagent has valid frontmatter, that read-only roles cannot edit files,
and that each Codex agent carries exactly the same instructions as its Claude counterpart.

Usage: python3 tests/agents_test.py   (needs Python 3.11+ for tomllib)
"""

import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLAUDE_AGENTS = ROOT / "global" / "claude" / "agents"
CODEX_AGENTS = ROOT / "global" / "codex" / "agents"

READ_ONLY_ROLES = {"researcher", "reviewer", "auditor"}
WRITE_TOOLS = {"Edit", "Write", "NotebookEdit"}
MODELS = {"haiku", "sonnet", "opus", "inherit"}
FRONTMATTER = re.compile(r"\A---\n(.*?)\n---\n\n(.*)\Z", re.DOTALL)

failures = []


def check(condition, message):
    """Record a failed check without stopping the run.

    Args:
        condition: True when the check passes.
        message: What was expected, shown when the check fails.
    """
    if not condition:
        failures.append(message)


def read_claude_agent(path):
    """Split a Claude agent file into its frontmatter fields and its instruction body.

    Args:
        path: Path to the agent's Markdown file.

    Returns:
        A (fields, body) tuple, or (None, None) when the frontmatter is malformed.
    """
    match = FRONTMATTER.match(path.read_text())
    if not match:
        return None, None
    fields = {}
    for line in match.group(1).splitlines():
        key, _, value = line.partition(":")
        fields[key.strip()] = value.strip()
    return fields, match.group(2)


claude_bodies = {}
for path in sorted(CLAUDE_AGENTS.glob("*.md")):
    role = path.stem
    fields, body = read_claude_agent(path)
    check(fields is not None, f"{path.name}: frontmatter is missing or malformed")
    if fields is None:
        continue
    claude_bodies[role] = body
    check(fields.get("name") == role, f"{path.name}: name must be '{role}'")
    check(bool(fields.get("description")), f"{path.name}: description is empty")
    check(bool(fields.get("tools")), f"{path.name}: tools must be listed explicitly")
    check(fields.get("model") in MODELS, f"{path.name}: model must be one of {sorted(MODELS)}")
    tools = {tool.strip() for tool in fields.get("tools", "").split(",")}
    if role in READ_ONLY_ROLES:
        check(not tools & WRITE_TOOLS, f"{path.name}: read-only role lists {tools & WRITE_TOOLS}")

check(bool(claude_bodies), "no Claude agents found")

for path in sorted(CODEX_AGENTS.glob("*.toml")):
    role = path.stem
    try:
        agent = tomllib.loads(path.read_text())
    except tomllib.TOMLDecodeError as error:
        check(False, f"{path.name}: invalid TOML ({error})")
        continue
    check(agent.get("name") == role, f"{path.name}: name must be '{role}'")
    check(bool(agent.get("description")), f"{path.name}: description is empty")
    check(role in claude_bodies, f"{path.name}: no matching Claude agent {role}.md")
    if role in claude_bodies:
        check(
            agent.get("developer_instructions") == claude_bodies[role],
            f"{path.name}: developer_instructions differ from {role}.md (update both together)",
        )

for message in failures:
    print(f"FAIL  {message}")
if failures:
    print(f"{len(failures)} check(s) failed")
    sys.exit(1)
print("All agent checks passed")
