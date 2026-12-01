---
name: review
description: Independent review of the current branch. Sends the diff to Codex's reviewer so a different model checks Claude's work, runs the auditor when the change needs it, and saves the results for the PR and the merge gates.
---

# /review

Get an independent review of the current branch before it is committed as done or opened as a
PR. The review comes from the **other tool**: Codex reviews Claude's work. That is merge gate 3
in the global rules.

## 1. Collect the inputs

- Base branch: `main` unless the user or `AGENTS.md` names another.
- The slice or milestone plan from `docs/current-milestone.md`.
- Make sure the work to review is committed or staged; note which.

## 2. Cross-tool review with Codex

Run Codex read-only and save its final answer. Always name the model with `-m`: a model pinned in
`~/.codex/config.toml` may not be available on a ChatGPT plan, and Codex then fails or falls back
without saying so. Use `$CODEX_REVIEW_MODEL` if it is set, else the model `AGENTS.md` names for
Codex reviews; if neither is set, ask Ricky once which model his plan offers and record it in
`AGENTS.md`.

```bash
mkdir -p .agentic/reviews
codex exec --sandbox read-only -m "$CODEX_REVIEW_MODEL" \
  --output-last-message ".agentic/reviews/$(git branch --show-current)-review.md" \
  "Act as the reviewer defined in ~/.codex/agents/reviewer.toml: read that file and follow its \
developer_instructions exactly. Review the changes on this branch against <BASE> \
(git diff <BASE>...HEAD, plus any uncommitted changes) for this plan: <ONE-PARAGRAPH PLAN \
AND ACCEPTANCE CRITERIA>. Read AGENTS.md and docs/ for the project's rules. Return only the \
review in the required format."
```

Replace the `<...>` parts. Keep the prompt short: the reviewer reads the repo itself.

Then check it really ran: the command exited 0 and the review file is not empty. If not, show
Ricky the error in one line; never fall back silently.

If `codex` is missing, not signed in, out of quota, or failed as above, use the Claude
`reviewer` subagent with the same brief instead, and record "reviewed by Claude, not
cross-tool" and why. Under `agent-merges` that means gate 3 is **not** met.

## 3. Audit when needed

Run the `auditor` subagent (or the Codex auditor the same way as above) when the diff:
adds or changes a dependency or lockfile; touches auth, sessions, secrets, or permissions;
handles user input, file paths, shell commands, SQL, or outbound URLs; or calls an external
service or a model.

Save its output to `.agentic/reviews/<branch>-audit.md`.

## 4. Act on the findings

Findings are hypotheses. For each one:

- **Real and in scope:** fix it (as the implementer), then re-run the relevant checks.
- **Real but out of scope:** add it to the PR's "Follow-ups".
- **Not real:** note in one line why, citing what you checked.
- **Security findings** stay open until Ricky decides, unless the fix is obvious and small.

After fixes, review again only if a fix changed behavior. Stop after two review rounds and hand
the rest to Ricky.

## 5. Report

```text
## Review
Reviewer: Codex (cross-tool) | Claude (fallback)
Status: PASS | FINDINGS - <n fixed, n deferred, n rejected>
Audit: PASS | FINDINGS | not needed (<reason>)
Files: .agentic/reviews/<branch>-review.md, .agentic/reviews/<branch>-audit.md
```

`.agentic/` is scratch space for handoffs; it should be gitignored.
