# M6 pilot results

Run 1: SWE Knowledge Builder (new repo), December 1, 2026. Run 2 (RoomFit, "Complete this look
from one shop") is still to come. The model findings below are **provisional** until Run 2
confirms them; the role files keep their current models until then.

## Models per role

| Role | Model tried | Enough? | Notes |
| --- | --- | --- | --- |
| Planner | Haiku | Yes | |
| Test writer, first pass | Haiku | Mostly | One test-data error and one unused parameter; the implementer caught both |
| Test writer, edge cases | Haiku | Yes | |
| Implementer | Sonnet | Yes | |
| Auditor | Haiku | Yes | |
| Reviewer (Codex) | Codex | Yes | Found 3 real issues |
| Reviewer (Claude) | | Not run | |
| Researcher | | Not run | |

Still to test: the Claude reviewer and the researcher, and the planted bug and fake secret from
the pilot checklist.

## Kit fixes from Run 1

| Finding | Fix |
| --- | --- |
| Codex rejected the model pinned in `~/.codex/config.toml` for a ChatGPT account, and the review fell back silently | `/review` passes `-m "$CODEX_REVIEW_MODEL"` and checks the result; README adds a smoke test |
| Role agents and their limits were missing until Claude Code restarted; a general-purpose stand-in escaped `role_limits` | README says to restart; rules forbid stand-ins |
| The secrets hook flagged `.env.example}.get(rel,` inside a `python -c` command | Shell words are split into path-like runs; `$(cat .env)` is now caught too |
| A brand-new repo had no `main`, so the bootstrap PR had nothing to target | `/bootstrap` checks and asks Ricky to push the first commit |
| Scaffold templates moved: `uv init --app` makes `src/`; Vite uses oxlint, TypeScript 7, Vite 8 | `/bootstrap` notes say to follow the generators and record the result |
| Stacked PRs under agent-commits weren't described | Global rules describe stacking |
| Role briefs didn't say who the report is for | Every role reports only to the orchestrator |
| Two sessions could share one checkout | Rule: one session per checkout; use a worktree |
| Docs assumed the kit lives at `~/agentic-workflow` | README clones into `~/Personal Projects`; any path works |

## Still open

- The dependency "ask" hook did not prompt in auto mode. Check in Run 2 whether auto mode
  resolves "ask" by itself; if so, decide with Ricky whether dependencies should be a hard
  block with a message instead.
- Not yet confirmed live: the Stop hook stops after one failed check (`stop_hook_active`), and
  `role_limits` blocks a reviewer edit.
