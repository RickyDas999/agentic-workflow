# agentic-workflow

A reusable configuration kit for AI-assisted software development with Claude Code and Codex
CLI. Install it once, and every project on your machine gets the same working rules, role agents,
pipelines, and guardrails. It needs nothing beyond a Claude Pro and a ChatGPT Plus plan.

The plan, design, and milestones are in [`docs/PLAN.md`](docs/PLAN.md). Decisions are recorded
in [`docs/decisions-log.md`](docs/decisions-log.md).

## Install

Requirements: git, bash, [Claude Code](https://code.claude.com), and
[Codex CLI](https://github.com/openai/codex), each signed in with your plan.

Clone it anywhere; a path with spaces is fine. These steps use `~/Personal Projects`:

```bash
cd ~/"Personal Projects"
git clone https://github.com/RickyDas999/agentic-workflow
cd agentic-workflow
./install.sh --dry-run   # see what would change
./install.sh             # link the kit into ~/.claude and ~/.codex
```

Then finish setup:

1. **Restart Claude Code** (quit every open session). Agents, skills, and hooks load at startup;
   until you restart, the role agents are missing and their limits don't apply.
2. **Pick the Codex model for reviews.** Run `codex`, type `/model`, and note a model your plan
   offers. Add `export CODEX_REVIEW_MODEL=<that model>` to your shell profile (`~/.zshrc`), then
   open a new terminal.
3. **Smoke-test Codex:** `codex exec -m "$CODEX_REVIEW_MODEL" "say OK"` should print OK. If it
   errors, `/review` can't do the cross-tool review.
4. In Claude Code, `/agents` should list the six roles, and typing `/` should show `/bootstrap`,
   `/feature`, `/bugfix`, `/milestone`, and `/review`.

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
| `global/claude/skills/*` | `~/.claude/skills/` | Claude Code skills (pipelines and `/bootstrap`) |
| `global/codex/agents/*` | `~/.codex/agents/` | Codex custom agents |
| `global/claude/hooks/` | `~/.claude/hooks/agentic-workflow` | Hook scripts |
| `global/claude/settings.json` | merged into `~/.claude/settings.json` | Hooks and permission rules |

Agents and skills are linked one at a time, so ones you add yourself are left alone. Settings are
*merged*, not linked: the kit adds only its own hook entries and permission rules to your
`settings.json` (after backing it up), and `--uninstall` removes exactly those.

## Layout

```
install.sh            links the kit into ~/.claude and ~/.codex
global/RULES.md       working rules shared by Claude Code and Codex
global/claude/agents/ Claude Code subagents, one per role
global/claude/skills/ Claude Code skills: /review, /bugfix, /feature, /milestone, /bootstrap
  bootstrap/templates/  the project layer /bootstrap writes into each repo
global/codex/agents/  Codex custom agents (reviewer, auditor)
global/claude/hooks/  guardrail hooks (Python, standard library only)
global/claude/settings.json  hook wiring and permission rules merged into yours
scripts/              settings merge script
docs/PLAN.md          goals, design, rules of engagement, milestones
docs/decisions-log.md dated decisions and who made them
tests/                tests for the install script, agents, skills, and hooks
.github/workflows/    CI: shellcheck and all tests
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

Each pipeline appends a line per step to `.agentic/progress.md` (time, step, agent, files,
result), so you can follow along in your IDE. Keep it open in a side pane.

`/review` calls `codex exec --sandbox read-only`, so Codex can read the repo but not change it.
If Codex is unavailable it falls back to the Claude reviewer and records that the cross-tool
merge gate was not met. Review notes go to `.agentic/reviews/`, which projects should gitignore.

## Starting or adopting a project

In any repo, new or existing, open Claude Code and run `/bootstrap`. It:

1. Reads what is already there and never overwrites a file; existing ones are merged or skipped.
2. Asks you, in one message, for the project's purpose, users, goals, non-goals, constraints,
   definition of done, stack, autonomy level, and whether to add CI.
3. Writes the project layer on an `m0-bootstrap` branch and opens a PR. You merge it, unless you
   chose `agent-merges`, in which case the agent may merge it once the merge gates pass:

| File | Purpose |
| --- | --- |
| `AGENTS.md` | Rules for every agent: docs to read, autonomy level, commands, conventions, boundaries |
| `CLAUDE.md` | Imports `AGENTS.md`, plus Claude-only notes |
| `docs/PROJECT.md` | Goals, users, non-goals, constraints, definition of done |
| `docs/ARCHITECTURE.md` | Stack, layout, external boundaries, durable decisions |
| `docs/current-milestone.md` | What is built now and the active milestone's slices |
| `docs/decisions-log.md` | Dated decisions and who made them |
| `scripts/check.sh` | Every check (Ruff, Pyright, pytest, the frontend linter, tsc, Vitest); run by the Stop hook and CI |
| `.github/pull_request_template.md` | Requirement, invariants, verification, review, merge gates, AI use, human checks |
| `.github/workflows/ci.yml` | Optional; free, runs `scripts/check.sh` |
| `.gitignore`, `.env.example` | Keep secrets and `.agentic/` out of git |

Scaffolding the app itself is the next slice, done with `/feature` after that PR merges.

## Guardrails

Hooks are deterministic: unlike instructions, they run every time. They need `python3`.

| Hook | When | What it does |
| --- | --- | --- |
| `protect_secrets.py` | Before Read, Edit, Write, Grep, Glob, Bash | Blocks `.env` files (not `.env.example`), private keys, and credentials or secrets files |
| `guard_commands.py` | Before Bash | Denies force pushes and pushes to `main`/`master`; asks you before any command that adds a dependency |
| `role_limits.py` | Before Edit and Write | Keeps the researcher, reviewer, and auditor read-only, the planner in `docs/`, and the test writer in test files |
| `format_on_edit.py` | After Edit and Write | Formats the file with the project's own Ruff or Prettier, if it has one |
| `check_before_stop.py` | When Claude is about to finish | Runs the project's `scripts/check.sh` if it has one and files changed; on failure Claude keeps working |

A broken hook never stops your work: on unexpected input every hook lets the call through.
Codex has no hooks; it relies on its sandbox and the same rules in `AGENTS.md`.

## Tests

```bash
./tests/install_test.sh
python3 tests/agents_test.py   # Python 3.11+
python3 tests/skills_test.py
python3 tests/hooks_test.py
python3 tests/templates_test.py
```

The install test runs against a throwaway copy of the kit and a fake home folder, so it never
touches your real config. CI runs both tests, plus `shellcheck`, on every pull request.
