---
name: bugfix
description: Fix one bug with a failing test first, a root-cause fix, and a quick review. One agent; no pipeline overhead.
---

# /bugfix

For a single bug with a clear symptom. If the "bug" turns out to be a missing feature or a
design problem, stop and say so; it needs `/feature` or `/milestone` instead.

Do this yourself in the main session. Use a `researcher` subagent only if finding the cause
needs a wide search.

## Steps

1. **Read the rules.** `AGENTS.md` for the check commands and autonomy level.
2. **Reproduce.** Write a focused test that fails because of the bug, and run it to see the
   real error. If you can't reproduce it, stop and report what you tried.
3. **Find the root cause.** Form one hypothesis from the error, check the smallest relevant
   code, and confirm before changing anything.
4. **Fix the cause,** not the symptom. Change as little as possible. Never edit the new test to
   make it pass.
5. **Run checks.** The targeted test, then the project's full checks from `AGENTS.md`.
6. **Review.** Run `/review`. For a one-line fix with an obvious cause, a Claude `reviewer`
   subagent is enough unless the project uses `agent-merges`.
7. **Commit** (if `agent-commits` or `agent-merges`): one `fix:` commit with the test and the fix
   together, on a `fix/<short-name>` branch. Open a PR if the project works through PRs.
8. **Report** in the global format, plus one sentence on what caused the bug.

After two failed fix attempts on the same error, stop and report the attempts and the error.
