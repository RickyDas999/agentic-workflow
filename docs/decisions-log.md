# Decisions log

Running record of decisions for this kit. Newest last.

| Date | Decision | By |
| --- | --- | --- |
| 2026-11-28 | Build on Claude Code (primary) and Codex CLI (reviewer, overflow); no spend beyond Pro and Plus. | Ricky |
| 2026-11-28 | Multi-agent design: orchestrator plus role agents, one writer per branch, handoffs through repo files. | Ricky |
| 2026-11-28 | No headless orchestrator script; build only the configuration layer. | Ricky |
| 2026-11-28 | Small commits per unit of work; changes land through PRs to keep the repo clean. | Ricky |
| 2026-11-28 | Default stack for the project starter: Python (uv, Ruff, pytest, Pyright) and React (Vite, TypeScript, Vitest, ESLint, Prettier, Playwright). | Claude (proposed; Ricky did not object) |
| 2026-11-28 | `AGENTS.md` holds a project's shared rules for every agent, because Codex loads it for every task. FridgeFit used it as the reviewer contract; that contract moves into the reviewer role (M2). | Claude (to confirm) |
| 2026-11-28 | The global working rules live in one file, `global/RULES.md`, linked to both `~/.claude/CLAUDE.md` and `~/.codex/AGENTS.md`. | Claude (to confirm) |
| 2026-11-28 | GitHub Actions are allowed. The kit's CI runs shellcheck and the install test on every PR; no paid API calls in CI. | Ricky (Actions allowed); Claude (what CI runs) |
