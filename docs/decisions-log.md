# Decisions log

Running record of decisions for this kit. Newest last.

| Date | Decision | By |
| --- | --- | --- |
| 2026-11-28 | Build on Claude Code (primary) and Codex CLI (reviewer, overflow); no spend beyond Pro and Plus. | Ricky |
| 2026-11-28 | Multi-agent design: orchestrator plus role agents, one writer per branch, handoffs through repo files. | Ricky |
| 2026-11-28 | No headless orchestrator script; build only the configuration layer. | Ricky |
| 2026-11-28 | Small commits per unit of work; changes land through PRs to keep the repo clean. | Ricky |
| 2026-11-28 | Default stack for the project starter: Python (uv, Ruff, pytest, Pyright) and React (Vite, TypeScript, Vitest, ESLint, Prettier, Playwright). | Claude (proposed; Ricky did not object) |
| 2026-11-28 | `AGENTS.md` holds a project's shared rules for every agent, because Codex loads it for every task. FridgeFit used it as the reviewer contract; that contract moves into the reviewer role (M2). | Claude; confirmed by Ricky |
| 2026-11-28 | The global working rules live in one file, `global/RULES.md`, linked to both `~/.claude/CLAUDE.md` and `~/.codex/AGENTS.md`. | Claude; confirmed by Ricky |
| 2026-11-28 | GitHub Actions are allowed. The kit's CI runs shellcheck and the install test on every PR; no paid API calls in CI. | Ricky (Actions allowed); Claude (what CI runs) |
| 2026-11-28 | M2: Codex gets only the reviewer and auditor roles. When Claude's quota runs out, Codex's default agent implements under the same `AGENTS.md` rules, so no Codex implementer is needed. | Claude; confirmed by Ricky |
| 2026-11-28 | M2: Role models: Haiku for the researcher, Sonnet for planner, test writer, reviewer, and auditor, and the main session's model for the implementer, to save quota. Codex agents use the session's model at medium reasoning effort. | Claude; confirmed by Ricky |
| 2026-11-28 | M2: The orchestrator has no agent file; it is the main session, and its instructions are the pipeline skills (M3). | Claude; confirmed by Ricky |
| 2026-11-28 | M2: Shared role text is duplicated between Claude and Codex files rather than generated, and a test keeps them identical. No build step. | Claude; confirmed by Ricky |
| 2026-11-28 | Model per role is provisional: the M6 pilot tests each role on smaller models to find the cheapest one that does the job. | Ricky |
| 2026-11-28 | Autonomy levels per project (`developer-commits`, `agent-commits`) confirmed, plus a third, `agent-merges`: agents may merge their own PRs once they are fully reviewed, tested across agents, and free of security findings. | Ricky |
| 2026-11-28 | `agent-merges` gates: CI green, clean test-writer edge pass, cross-tool reviewer PASS, auditor PASS, no dependency/migration/auth/rules changes, inside the milestone. Default level when unset is `agent-commits`. | Claude; confirmed by Ricky (for now) |
| 2026-11-28 | M3: `/review` hands the diff to Codex with one `codex exec --sandbox read-only` call per review. This is a single review step inside a skill, not a headless orchestrator. | Claude; confirmed by Ricky |
| 2026-11-28 | M3: Handoff notes (reviews, audits) go to `.agentic/` in each project, gitignored; results that matter are copied into the PR description. | Claude; confirmed by Ricky |
| 2026-11-28 | M3: Review loops stop after two rounds, and fix loops after two attempts on the same error, then hand off to Ricky. | Claude; confirmed by Ricky |
| 2026-11-28 | M4: Hooks are Python using only the standard library, since Ricky works in Python and macOS ships `python3`; no `jq` or other installs. | Claude; confirmed by Ricky |
| 2026-11-28 | M4: New dependencies trigger a permission prompt (Ricky approves or declines in the session) rather than a hard block; force pushes and pushes to `main` are hard blocks. | Claude; confirmed by Ricky |
| 2026-11-28 | M4: Hooks fail open: a hook that gets unexpected input lets the call through, so a broken guardrail never stops work. | Claude; confirmed by Ricky |
| 2026-11-28 | M4: The Stop hook is opt-in per project through `scripts/check.sh` (added by the project starter in M5), runs only when files changed, and never blocks twice in a row. | Claude; confirmed by Ricky |
| 2026-11-28 | M4: No Codex config changes. Codex has no hooks; it keeps its own sandbox and approval settings and follows `AGENTS.md`. | Claude; confirmed by Ricky |
| 2026-11-29 | M5: Project templates live inside the `/bootstrap` skill and end in `.tmpl`, so agents working in the kit never load them as real instructions. | Claude; confirmed by Ricky |
| 2026-11-29 | M5: `/bootstrap` never overwrites a file; existing ones are merged (with Ricky's OK) or skipped. Its PR follows the autonomy level Ricky picks in the interview: under `agent-merges` the agent may merge it once the merge gates pass (gate 5 is waived for this PR only); otherwise Ricky merges. | Claude; confirmed by Ricky with the agent-merges override |
| 2026-11-29 | M5: `/bootstrap` writes only the project layer. Scaffolding the app (`uv init`, Vite) is the next M0 slice through `/feature`, so new dependencies go through the approval hook. | Claude; confirmed by Ricky |
| 2026-11-29 | M5: One `scripts/check.sh` per project is the single list of checks, used by the Stop hook, CI, and Ricky alike. | Claude; confirmed by Ricky |
| 2026-12-01 | M6: Pipelines log one line per step to `.agentic/progress.md` (gitignored, not committed) so Ricky can follow agent work from his IDE. | Claude; confirmed by Ricky |
| 2026-12-01 | M6: Run 1 model findings are provisional (see `docs/pilot-results.md`); role models stay unchanged until the RoomFit run confirms them. | Claude; confirmed by Ricky |
| 2026-12-01 | M6: Follow the Vite template's own linter (oxlint today) instead of requiring ESLint and Prettier; `scripts/check.sh` calls `npm run lint` either way. | Claude; confirmed by Ricky |
| 2026-12-01 | M6: `/review` always names the Codex model through `CODEX_REVIEW_MODEL`, set once in Ricky's shell profile. | Claude; confirmed by Ricky |
