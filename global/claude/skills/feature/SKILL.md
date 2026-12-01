---
name: feature
description: Build one approved slice test-first using the role agents (test writer, implementer, reviewer, auditor). Use for each slice of a milestone, or for a small standalone feature.
---

# /feature

One slice = one behavior = one commit. You are the orchestrator: you brief the role agents,
check each handoff, and never let two agents write code at once.

Log each step to `.agentic/progress.md` as the global rules describe.

## 0. Size it

- Fits in one sentence and touches one or two files? Do it yourself, test first, then `/review`.
- More than one behavior? Split it into slices, or use `/milestone`.

## 1. Make sure the slice is planned

The slice must be in `docs/current-milestone.md` with acceptance criteria. If it isn't, run the
`planner` subagent and get Ricky's OK on the plan before writing code.

## 2. Tests first

Brief the `test-writer` subagent for a **first pass**: the slice, its acceptance criteria, and
the files in scope. Check that each new test fails for the right reason.

## 3. Implement

Brief the `implementer` subagent with the slice and the failing tests. It is the only agent
that edits production code. Check its report: tests pass, project checks pass, nothing outside
the slice changed (`git diff --stat`).

## 4. Edge cases

Brief the `test-writer` again for an **edge-case pass**. If it finds failing behavior, send the
finding back to the `implementer`. At most two rounds; then report to Ricky.

## 5. Review

Run `/review`. Fix or defer findings as it describes.

## 6. Commit and record

- Commit if the autonomy level allows: one `feat:` commit for the slice (tests included).
- Mark the slice done in `docs/current-milestone.md`.
- Add any decision made during the slice to `docs/decisions-log.md`.

## Briefs

Every brief to a subagent states: the objective, the files in scope, what "done" means, and
the output format the agent must return. Hand off through files (plan, tests, review notes),
not by pasting long context.

## Report

The global report format, plus: test-writer findings, reviewer status, and audit status.
