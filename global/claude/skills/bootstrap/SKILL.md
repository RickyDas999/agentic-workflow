---
name: bootstrap
description: Set up the agentic-workflow project layer in a new or existing repo. Interviews Ricky for goals and constraints, then adds AGENTS.md, CLAUDE.md, project docs, a check script, a PR template, and optional CI without overwriting anything.
---

# /bootstrap

Add the project layer to the current repository. The templates are in this skill's
`templates/` folder; each file ends in `.tmpl`, which you drop when writing it into the project.
Log each step to `.agentic/progress.md` as the global rules describe.

## 1. Look before writing

- Confirm you are at the repository root and on a branch named `m0-bootstrap` (create it from
  the default branch if needed). Never work on `main`.
- A brand-new repo may have no commits, or none on `origin`, so a PR has nothing to target. Check
  with `git ls-remote --heads origin`. If the default branch is missing, ask Ricky to push the
  first commit himself (`git push -u origin main`; the guard hook stops agents pushing to `main`),
  or next time to create the repo with `gh repo create <name> --private --clone --add-readme`.
  Work on `m0-bootstrap` locally while you wait.
- List which target files already exist (table in step 4). **Never overwrite an existing file.**
  For each one that exists, read it and plan to merge the missing parts in; show Ricky the
  merge before writing it.
- Detect the layout: where `pyproject.toml` and `package.json` live (for example `backend/` and
  `frontend/`, or the root). Detect the commands the project already uses, from its README,
  `package.json` scripts, `pyproject.toml`, and any existing CLAUDE.md or CI.

## 2. Interview Ricky

Ask these in one message, prefilled with what you detected, so he can answer in one reply:

1. Project name, and one or two sentences on what it does.
2. Who it is for.
3. Goals (up to five) and non-goals.
4. Constraints: deadlines, budget, hosting, data or privacy limits.
5. Definition of done for a milestone.
6. Stack and layout. Default: Python with uv, FastAPI, Ruff, pytest, Pyright in `backend/`;
   React with Vite, TypeScript, Vitest, and whatever linter the current Vite template sets up, in
   `frontend/`.
7. Autonomy level: `developer-commits`, `agent-commits` (default), or `agent-merges`.
8. Add the CI workflow? (Recommended: yes. It is free and runs `scripts/check.sh`.)

Don't invent answers. Anything he skips becomes a `TODO:` line in the doc, not a guess.

## 3. Fill the placeholders

| Placeholder | Value |
| --- | --- |
| `{{PROJECT_NAME}}` | Project name |
| `{{PURPOSE}}` | One or two sentences on what it does |
| `{{USERS}}` | Who it is for |
| `{{GOALS}}` | Goals as a bulleted list |
| `{{NON_GOALS}}` | Non-goals as a bulleted list |
| `{{CONSTRAINTS}}` | Constraints as a bulleted list |
| `{{DONE}}` | Definition of done as a bulleted list |
| `{{STACK}}` | Stack as a bulleted list, one line per layer |
| `{{STACK_SUMMARY}}` | The stack in one line |
| `{{AUTONOMY}}` | The chosen autonomy level |
| `{{BACKEND_DIR}}` | Backend folder, for example `backend` (`.` for the root) |
| `{{FRONTEND_DIR}}` | Frontend folder, for example `frontend` |
| `{{DATE}}` | Today, `YYYY-MM-DD` |

After filling, no `{{` may remain in any written file.

## 4. Write the files

| Template | Written to | If it already exists |
| --- | --- | --- |
| `AGENTS.md.tmpl` | `AGENTS.md` | Merge: keep its rules, add missing sections |
| `CLAUDE.md.tmpl` | `CLAUDE.md` | Move its project rules into `AGENTS.md` (ask first), keep Claude-only notes, add `@AGENTS.md` |
| `docs/PROJECT.md.tmpl` | `docs/PROJECT.md` | Skip; suggest additions |
| `docs/ARCHITECTURE.md.tmpl` | `docs/ARCHITECTURE.md` | Skip; suggest additions |
| `docs/current-milestone.md.tmpl` | `docs/current-milestone.md` | Skip |
| `docs/decisions-log.md.tmpl` | `docs/decisions-log.md` | Append the two setup rows |
| `scripts/check.sh.tmpl` | `scripts/check.sh` (make it executable) | Skip; make sure `AGENTS.md` names it |
| `.github/pull_request_template.md.tmpl` | `.github/pull_request_template.md` | Skip |
| `.github/workflows/ci.yml.tmpl` | `.github/workflows/ci.yml` (only if Ricky said yes) | Skip; suggest a `scripts/check.sh` step |
| `gitignore.tmpl` | `.gitignore` | Append only the lines it lacks |
| `env.example.tmpl` | `.env.example` | Skip |

Then edit the **Commands** section of `AGENTS.md` so it matches the project's real commands.
Remove the backend or frontend lines if the project has no such part.

Existing projects with their own docs (like a `docs/HANDOFF.md`): link them from the
"Read first" table instead of copying their content.

## 5. Check and commit

1. Run `scripts/check.sh`. A part that isn't scaffolded yet is skipped; anything that runs must
   pass, or you report why.
2. Commit in small units with `chore:` or `docs:` prefixes, for example: agent instructions;
   project docs; check script and CI; gitignore and env example.
3. Push `m0-bootstrap` and open a PR using the new PR template. List every skipped or merged
   file and every `TODO:` left for Ricky.
4. Follow the autonomy level Ricky chose in the interview:
   - `developer-commits` or `agent-commits`: stop. Ricky merges.
   - `agent-merges`: run `/review` on the branch, then merge once the merge gates in the global
     rules pass. Gate 5 is waived for this PR only, because its `AGENTS.md` and CI changes are the
     setup Ricky asked for in the interview. Any gate that fails or is unclear leaves the PR for
     Ricky.

## Not part of /bootstrap

Scaffolding the app itself is the next slice of M0, done with `/feature` once this PR is merged.
New dependencies prompt Ricky through the guardrail hook. Use the generators' current defaults and
then make `AGENTS.md` and `docs/ARCHITECTURE.md` match what they produced, because templates
move. As of the pilot (December 2026):

- `uv init --app` creates a `src/` layout. Keep it or use `app/`, and write down which.
- `npm create vite@latest -- --template react-ts` sets up oxlint (not ESLint or Prettier),
  TypeScript 7, and Vite 8. `scripts/check.sh` calls `npm run lint`, so any linter works.
