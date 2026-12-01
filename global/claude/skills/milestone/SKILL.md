---
name: milestone
description: Run a whole milestone, from plan and approval through test-first slices, review, and a PR, merging only when the project allows it and every merge gate passes.
---

# /milestone

One milestone = one branch = one PR. This is the RoomFit loop, using the role agents.

Log each step to `.agentic/progress.md` as the global rules describe. Slices run through
`/feature` log their own steps.

## 1. Branch

Cut `m<N>-<short-name>` from the latest base branch. Don't start milestone N+1 until N is
merged, unless Ricky says to stack.

## 2. Plan, then stop

Run the `planner` subagent for this milestone. Use `researcher` subagents first if the plan
depends on code or docs you haven't read; they can run in parallel.

Post the plan summary to Ricky: slices, non-goals, and open decisions with a recommendation
each. **Wait for his OK** before writing code. Record his answers in `docs/decisions-log.md`.

## 3. Build each slice

Run `/feature` for each slice in order. One slice, one commit. Push the branch after each slice
so progress is visible.

## 4. Milestone review

When every slice is done:

1. Run the project's full checks.
2. Run `/review` against the base branch for the whole milestone diff.
3. Run the auditor if any slice met the audit triggers.

## 5. Open the PR

Use the project's PR template if it has one. Otherwise use these sections:

- What this milestone does
- How to try it (commands)
- Tests added
- Review and audit results (status, what was fixed, what was deferred)
- Merge gates (agent-merges projects only: each gate, pass or fail, with evidence)
- Decisions I need from Ricky
- Follow-ups (out of scope, not built)

Assign Ricky. Wait for CI and fix any failure at its root cause.

## 6. Merge or stop

- `agent-commits`: stop. Ricky merges.
- `agent-merges`: merge only if every merge gate in the global rules passes on the latest
  commit, and the PR says so. Otherwise stop and tell Ricky which gate failed.

## 7. Close out

Update `docs/current-milestone.md` (milestone complete, what shipped, what changed from the
plan) and stop. Report to Ricky in a few lines with the PR link.
