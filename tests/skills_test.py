"""Consistency checks for the kit's skills.

Checks that every skill has valid frontmatter, and that every subagent and slash command a skill
mentions actually exists in the kit, so a renamed role or skill can't leave a pipeline broken.

Usage: python3 tests/skills_test.py
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "global" / "claude" / "skills"
AGENTS = ROOT / "global" / "claude" / "agents"
FRONTMATTER = re.compile(r"\A---\n(.*?)\n---\n", re.DOTALL)
SUBAGENT_MENTION = re.compile(r"`([a-z-]+)` subagent")
COMMAND_MENTION = re.compile(r"`/([a-z-]+)`")

agent_names = {path.stem for path in AGENTS.glob("*.md")}
skill_dirs = sorted(path for path in SKILLS.iterdir() if path.is_dir())
skill_names = {path.name for path in skill_dirs}
failures = []

if not skill_dirs:
    failures.append("no skills found")

for skill_dir in skill_dirs:
    skill_file = skill_dir / "SKILL.md"
    if not skill_file.exists():
        failures.append(f"{skill_dir.name}/: SKILL.md is missing")
        continue
    text = skill_file.read_text()
    match = FRONTMATTER.match(text)
    if not match:
        failures.append(f"{skill_dir.name}/SKILL.md: frontmatter is missing or malformed")
        continue
    fields = dict(
        (key.strip(), value.strip())
        for key, _, value in (line.partition(":") for line in match.group(1).splitlines())
    )
    if fields.get("name") != skill_dir.name:
        failures.append(f"{skill_dir.name}/SKILL.md: name must be '{skill_dir.name}'")
    if not fields.get("description"):
        failures.append(f"{skill_dir.name}/SKILL.md: description is empty")
    for agent in sorted(set(SUBAGENT_MENTION.findall(text)) - agent_names):
        failures.append(f"{skill_dir.name}/SKILL.md: mentions unknown subagent '{agent}'")
    for command in sorted(set(COMMAND_MENTION.findall(text)) - skill_names):
        failures.append(f"{skill_dir.name}/SKILL.md: mentions unknown skill '/{command}'")

for name in ("bootstrap", "feature", "milestone"):
    skill_file = SKILLS / name / "SKILL.md"
    if skill_file.exists() and ".agentic/progress.md" not in skill_file.read_text():
        failures.append(f"{name}/SKILL.md: must log steps to .agentic/progress.md")

rules = ROOT / "global" / "RULES.md"
if "## Progress log" not in rules.read_text():
    failures.append("RULES.md: the Progress log section is missing")

for message in failures:
    print(f"FAIL  {message}")
if failures:
    print(f"{len(failures)} check(s) failed")
    sys.exit(1)
print("All skill checks passed")
