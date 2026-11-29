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
mkdir -p "$KIT/global/claude/agents" "$KIT/global/claude/hooks" "$KIT/scripts"
cp "$REPO_DIR/install.sh" "$KIT/"
cp "$REPO_DIR/global/RULES.md" "$KIT/global/"
cp "$REPO_DIR/global/claude/settings.json" "$KIT/global/claude/"
cp "$REPO_DIR/scripts/settings_merge.py" "$KIT/scripts/"
echo "fake hook" > "$KIT/global/claude/hooks/protect_secrets.py"
echo "fake agent" > "$KIT/global/claude/agents/reviewer.md"
KIT="$(cd "$KIT" && pwd -P)"

export HOME="$WORK/home"
unset CLAUDE_CONFIG_DIR CODEX_HOME
mkdir -p "$HOME/.claude/agents"
echo "my own rules" > "$HOME/.claude/CLAUDE.md"
echo "my own agent" > "$HOME/.claude/agents/mine.md"
echo '{"model": "sonnet", "permissions": {"allow": ["Bash(ls)"]}}' > "$HOME/.claude/settings.json"

# Read one value from settings.json with a Python expression over `s`.
setting() {
  python3 -c "import json, sys; s = json.load(open(sys.argv[1])); print($1)" \
    "$HOME/.claude/settings.json"
}

# Dry run changes nothing.
"$KIT/install.sh" --dry-run > /dev/null
check "dry run leaves an existing CLAUDE.md alone" \
  test "$(cat "$HOME/.claude/CLAUDE.md")" = "my own rules"
check "dry run creates no Codex folder" test ! -e "$HOME/.codex"
check "dry run leaves settings.json alone" test "$(setting "'hooks' in s")" = "False"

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
check "hooks folder is linked" \
  test "$(readlink "$HOME/.claude/hooks/agentic-workflow")" = "$KIT/global/claude/hooks"
check "settings keep your own model" test "$(setting "s['model']")" = "sonnet"
check "settings keep your own allow rule" test "$(setting "s['permissions']['allow']")" = "['Bash(ls)']"
check "settings gain the kit's .env deny rule" \
  test "$(setting "'Read(**/.env)' in s['permissions']['deny']")" = "True"
check "settings gain the kit's Stop hook" test "$(setting "len(s['hooks']['Stop'])")" = "1"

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
check "uninstall removes the hooks folder link" test ! -e "$HOME/.claude/hooks/agentic-workflow"
check "uninstall removes the kit's settings" test "$(setting "sorted(s)")" = "['model', 'permissions']"
check "uninstall keeps your own settings" test "$(setting "s['permissions']")" = "{'allow': ['Bash(ls)']}"

# Unknown options are rejected.
# shellcheck disable=SC2016  # $0 is expanded by the inner bash on purpose
check "unknown option exits with an error" \
  bash -c '! "$0" --bogus > /dev/null 2>&1' "$KIT/install.sh"

if [ "$FAILURES" -gt 0 ]; then
  echo "$FAILURES check(s) failed"
  exit 1
fi
echo "All checks passed"
