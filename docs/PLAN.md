# agentic-workflow: plan

The plan for this kit: what it is, how it is built, and the milestones. Ricky reviews and merges
every milestone. Last updated: 2026-11-28.

## 1. What we're building

A reusable configuration layer for Claude Code and Codex CLI, so every project Ricky builds
(usually a Python backend and a React frontend) gets the same engineering workflow without
copying files around by hand.

The kit has two parts:

1. **Global kit.** Installed once on Ricky's computer by `install.sh`, which links files from
   this repo into `~/.claude/` and `~/.codex/`. It holds the shared working rules, the role
   agents, the pipelines, and the guardrails. Improving a file here improves every project.
2. **Project starter.** A `/bootstrap` skill that adds the project layer to a new or existing
   repo: `AGENTS.md`, `CLAUDE.md`, `docs/PROJECT.md`, `docs/ARCHITECTURE.md`,
   `docs/current-milestone.md`, `docs/decisions-log.md`, and tool configs. It interviews Ricky
   for the project's goals and constraints and fills them in.

Claude Code and Codex are the harnesses. This kit only supplies what they load: instructions,
role definitions, skills, permission rules, and hook scripts.

### Constraints

- **No spend beyond Claude Pro and ChatGPT Plus.** No API keys, no paid services.
- **Usage limits are the real budget.** Both plans meter per 5 hours and per week, shared with
  chat. Pipelines scale effort to the task and default to cheaper models for helper roles.

### Non-goals (do not build)

- A headless orchestrator script that drives `claude -p` or `codex exec` (Ricky, 2026-11-28).
- LangChain / LangGraph or any framework that needs API keys.
- CI that calls a paid model API. GitHub Actions run only free, deterministic checks: the kit's
  own shellcheck and install test, and the optional project CI that `/bootstrap` can add.
- Agent teams or parallel writers on one branch.

## 2. Design

### Roles

One writer per branch at a time; any number of readers. Handoffs go through files in the repo
(spec, plan, review notes), not chat, so every role sees the same decisions.

| Role | Job | Access |
| --- | --- | --- |
| Orchestrator | The main session. Sizes the task, runs the pipeline, checks each handoff | Plans and task lists |
| Researcher | Explores code, docs, and libraries; returns short summaries | Read-only |
| Planner | Writes the milestone plan and slices into `docs/current-milestone.md` | Docs only |
| Test writer | Writes failing tests from acceptance criteria; hunts edge cases | Test files only |
| Implementer | Makes the tests pass, one slice at a time | The only code writer |
| Reviewer | Fresh-context review of the diff against the plan and invariants | Read-only |
| Auditor | Dependencies, secrets, trust boundaries | Read-only |

Claude Code runs the orchestrator and most roles as subagents. Codex runs the reviewer, so a
different model checks Claude's work, and serves as overflow when Claude's quota runs out.

### Pipelines

Skills the orchestrator follows, sized to the task:

- `/bugfix`: reproduce with a failing test, fix the root cause, review. One agent.
- `/feature`: plan, approve, test-first slices, test-writer pass, review, PR.
- `/milestone`: a series of `/feature` slices on one milestone branch, ending in one PR.
- `/review`: an independent review of the current diff.
- `/bootstrap`: set up the project layer in a repo.

### Lessons carried over from FridgeFit and RoomFit

- A handoff doc with goals, non-goals, rules of engagement, and milestones keeps agents in scope.
- `docs/current-milestone.md` as the snapshot of what is built now (FridgeFit).
- `docs/decisions-log.md` as a dated table of decisions and who made them (RoomFit).
- A per-milestone loop: plan, wait for OK, implement, test-writer pass, fresh-context review,
  checks green, PR, stop (RoomFit).
- A strict reviewer output format with a cap on findings, treating findings as hypotheses
  (FridgeFit `AGENTS.md`).
- PR sections for invariants, verification, AI assistance, human verification, and out of scope
  (FridgeFit PR template).
- Two autonomy levels: the agent commits and opens PRs (RoomFit), or the developer commits by
  hand to practice (FridgeFit). Each project picks one in `AGENTS.md`.

## 3. Rules of engagement (for agents building this kit)

1. **Never merge.** Never push to `main` after the initial commit, never force-push, never merge.
   Ricky reviews and merges every PR.
2. **One milestone = one branch = one PR.** Branch `m<N>-<short-name>`. Don't start milestone N+1
   until Ricky merges milestone N, unless he says to stack.
3. **Small commits, one per unit of work,** with conventional prefixes (`feat:`, `fix:`,
   `test:`, `docs:`, `chore:`). Never push a large batch of work in one commit.
4. **Stay inside the milestone.** Anything else goes under "Follow-ups" in the PR.
5. **Keep it explainable.** Plain Markdown and small shell scripts. No build step.

## 4. Milestones

### M1: Foundation
Plan, decisions log, shared global working rules (`global/RULES.md`, read by both Claude Code
and Codex), `install.sh` with dry run, backups, and uninstall, plus a test for it.

### M2: Role agents
Claude subagents in `global/claude/agents/` and Codex custom agents in `global/codex/agents/`
for the roles above, each with least-privilege tools and a fixed output format.

### M3: Pipelines
Skills for `/bugfix`, `/feature`, `/milestone`, and `/review`, including the Codex review handoff.

### M4: Guardrails
Permission rules and hooks: block reading `.env` and key files, require approval for new
dependencies, format on edit, run the project's checks before the agent reports done. Merged into
existing user settings, never overwriting them.

### M5: Project starter
`/bootstrap` skill and `templates/project/` for a Python + React repo: `AGENTS.md`, `CLAUDE.md`,
project docs, PR template, Ruff/pytest/Pyright and ESLint/Prettier/Vitest configs, optional CI.

### M6: Pilot
Run the kit on a small real project, record where agents stumble, and fold fixes back in.
Also find the cheapest model that does each role's job: run each role on the same pilot tasks
with Haiku, Sonnet, and the main session's model, compare the results against the role's output
format and acceptance criteria, and set each role's `model` to the smallest one that passes.
