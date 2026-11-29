#!/usr/bin/env bash
# Tests for install.sh. Runs against a throwaway copy of the kit and a fake home folder,
# so it never touches your real ~/.claude or ~/.codex.
#
# Usage: ./tests/install_test.sh

set -euo pipefail

REPO_DIR="$(cd "$(dirname "$0")/.." && pwd -P)"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

FAILURES=0

check() {
  local description="$1"
  shift
  if "$@"; then
    echo "pass  $description"
  else
    echo "FAIL  $description"
    FAILURES=$((FAILURES + 1))
  fi
}

# A copy of the kit with one fake agent, so per-entry linking is covered too.
KIT="$WORK/kit"
mkdir -p "$KIT/global/claude/agents"
cp "$REPO_DIR/install.sh" "$KIT/"
cp "$REPO_DIR/global/RULES.md" "$KIT/global/"
echo "fake agent" > "$KIT/global/claude/agents/reviewer.md"
KIT="$(cd "$KIT" && pwd -P)"

export HOME="$WORK/home"
unset CLAUDE_CONFIG_DIR CODEX_HOME
mkdir -p "$HOME/.claude/agents"
echo "my own rules" > "$HOME/.claude/CLAUDE.md"
echo "my own agent" > "$HOME/.claude/agents/mine.md"

# Dry run changes nothing.
"$KIT/install.sh" --dry-run > /dev/null
check "dry run leaves an existing CLAUDE.md alone" \
  test "$(cat "$HOME/.claude/CLAUDE.md")" = "my own rules"
check "dry run creates no Codex folder" test ! -e "$HOME/.codex"

# Install links everything and backs up what was there.
"$KIT/install.sh" > /dev/null
check "CLAUDE.md links to the kit rules" \
  test "$(readlink "$HOME/.claude/CLAUDE.md")" = "$KIT/global/RULES.md"
check "Codex AGENTS.md links to the kit rules" \
  test "$(readlink "$HOME/.codex/AGENTS.md")" = "$KIT/global/RULES.md"
check "kit agent is linked" \
  test "$(readlink "$HOME/.claude/agents/reviewer.md")" = "$KIT/global/claude/agents/reviewer.md"
check "your own agent is untouched" test ! -L "$HOME/.claude/agents/mine.md"
check "existing CLAUDE.md was backed up" \
  test "$(cat "$HOME"/.claude/CLAUDE.md.bak.*)" = "my own rules"

# Running again changes nothing.
second_run="$("$KIT/install.sh")"
check "second install reports only ok lines" \
  test -z "$(echo "$second_run" | grep -v '^ok ')"
# shellcheck disable=SC2012
check "second install makes no new backup" \
  test "$(ls -d "$HOME"/.claude/CLAUDE.md.bak.* | wc -l | tr -d ' ')" = "1"

# Uninstall removes the links and restores the backup.
"$KIT/install.sh" --uninstall > /dev/null
check "uninstall restores the original CLAUDE.md" \
  test "$(cat "$HOME/.claude/CLAUDE.md")" = "my own rules"
check "uninstall leaves no backup behind" \
  test -z "$(ls -d "$HOME"/.claude/CLAUDE.md.bak.* 2>/dev/null || true)"
check "uninstall removes the Codex link" test ! -e "$HOME/.codex/AGENTS.md"
check "uninstall removes the kit agent" test ! -e "$HOME/.claude/agents/reviewer.md"
check "uninstall keeps your own agent" test -f "$HOME/.claude/agents/mine.md"

# Unknown options are rejected.
# shellcheck disable=SC2016  # $0 is expanded by the inner bash on purpose
check "unknown option exits with an error" \
  bash -c '! "$0" --bogus > /dev/null 2>&1' "$KIT/install.sh"

if [ "$FAILURES" -gt 0 ]; then
  echo "$FAILURES check(s) failed"
  exit 1
fi
echo "All checks passed"
