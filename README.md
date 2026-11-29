# agentic-workflow

A reusable configuration kit for AI-assisted software development with Claude Code and Codex
CLI. Install it once, and every project on your machine gets the same working rules, role agents,
pipelines, and guardrails. It needs nothing beyond a Claude Pro and a ChatGPT Plus plan.

The plan, design, and milestones are in [`docs/PLAN.md`](docs/PLAN.md). Decisions are recorded
in [`docs/decisions-log.md`](docs/decisions-log.md).

## Install

Requirements: git, bash, [Claude Code](https://code.claude.com), and
[Codex CLI](https://github.com/openai/codex), each signed in with your plan.

```bash
git clone https://github.com/RickyDas999/agentic-workflow ~/agentic-workflow
cd ~/agentic-workflow
./install.sh --dry-run   # see what would change
./install.sh             # link the kit into ~/.claude and ~/.codex
```

The script links files instead of copying them, so `git pull` in this repo updates every project
at once. Any file it would replace is first moved to `<name>.bak.<timestamp>`. Running it again
is safe.

To remove the kit and restore your previous files:

```bash
./install.sh --uninstall
```

## What gets linked

| Kit file | Linked to | Read by |
| --- | --- | --- |
| `global/RULES.md` | `~/.claude/CLAUDE.md` | Claude Code, in every project |
| `global/RULES.md` | `~/.codex/AGENTS.md` | Codex, in every project |
| `global/claude/agents/*` | `~/.claude/agents/` | Claude Code subagents |
| `global/claude/skills/*` | `~/.claude/skills/` | Claude Code skills (pipelines) |
| `global/codex/agents/*` | `~/.codex/agents/` | Codex custom agents |

Agents and skills are linked one at a time, so ones you add yourself are left alone.

## Layout

```
install.sh            links the kit into ~/.claude and ~/.codex
global/RULES.md       working rules shared by Claude Code and Codex
global/claude/agents/ Claude Code subagents, one per role
global/claude/skills/ Claude Code skills: /review, /bugfix, /feature, /milestone
global/codex/agents/  Codex custom agents (reviewer, auditor)
docs/PLAN.md          goals, design, rules of engagement, milestones
docs/decisions-log.md dated decisions and who made them
tests/                tests for the install script and agent files
.github/workflows/    CI: shellcheck, install test, agent checks
```

## Role agents

| Role | Claude Code | Codex | Can edit | Model |
| --- | --- | --- | --- | --- |
| Researcher | `researcher` | | No | Haiku |
| Planner | `planner` | | Docs only | Sonnet |
| Test writer | `test-writer` | | Test files only | Sonnet |
| Implementer | `implementer` | | Yes, the only code writer | Same as the main session |
| Reviewer | `reviewer` | `reviewer` | No | Sonnet / Codex default |
| Auditor | `auditor` | `auditor` | No | Sonnet / Codex default |

The orchestrator is your main session; the pipelines below tell it how to use these roles. "Docs only" and "test files only" are enforced by each agent's instructions today
and by hooks in Milestone 4.

The Codex reviewer and auditor carry exactly the same instructions as their Claude versions, so
either tool can review. Edit both files together; `tests/agents_test.py` fails if they differ.

## Pipelines

Run these as slash commands in Claude Code. Each one is sized to the task.

| Skill | Use it for | What it runs |
| --- | --- | --- |
| `/bugfix` | One bug with a clear symptom | Failing test, root-cause fix, checks, quick review. One agent |
| `/feature` | One planned slice | Test writer (first pass), implementer, test writer (edge cases), `/review` |
| `/milestone` | A whole milestone | Planner, your approval, `/feature` per slice, milestone review, PR, gated merge |
| `/review` | Any branch before it ships | Codex reviewer (cross-tool), auditor when the change needs it |

`/review` calls `codex exec --sandbox read-only`, so Codex can read the repo but not change it.
If Codex is unavailable it falls back to the Claude reviewer and records that the cross-tool
merge gate was not met. Review notes go to `.agentic/reviews/`, which projects should gitignore.

## Tests

```bash
./tests/install_test.sh
python3 tests/agents_test.py   # Python 3.11+
python3 tests/skills_test.py
```

The install test runs against a throwaway copy of the kit and a fake home folder, so it never
touches your real config. CI runs both tests, plus `shellcheck`, on every pull request.
