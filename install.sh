#!/usr/bin/env bash
# Link the global kit into ~/.claude and ~/.codex.
#
# Usage:
#   ./install.sh              link everything (existing files are backed up first)
#   ./install.sh --dry-run    print what would change, change nothing
#   ./install.sh --uninstall  remove the kit's links and restore the latest backups
#
# Links point back into this repo, so `git pull` here updates every project at once.
# The kit's hooks and permission rules are merged into ~/.claude/settings.json, never over it.
# CLAUDE_CONFIG_DIR and CODEX_HOME override the default target folders.

set -euo pipefail

KIT_DIR="$(cd "$(dirname "$0")" && pwd -P)"
CLAUDE_HOME="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
CODEX_HOME="${CODEX_HOME:-$HOME/.codex}"
STAMP="$(date +%Y%m%d-%H%M%S)"
MODE="install"

case "${1:-}" in
  "") ;;
  --dry-run) MODE="dry-run" ;;
  --uninstall) MODE="uninstall" ;;
  *)
    echo "Unknown option: $1" >&2
    echo "Usage: ./install.sh [--dry-run | --uninstall]" >&2
    exit 2
    ;;
esac

# Print the planned links as "source<TAB>destination" lines.
planned_links() {
  printf '%s\t%s\n' "$KIT_DIR/global/RULES.md" "$CLAUDE_HOME/CLAUDE.md"
  printf '%s\t%s\n' "$KIT_DIR/global/RULES.md" "$CODEX_HOME/AGENTS.md"

  # Each agent or skill is linked on its own, so files you add yourself stay untouched.
  link_entries "$KIT_DIR/global/claude/agents" "$CLAUDE_HOME/agents"
  link_entries "$KIT_DIR/global/claude/skills" "$CLAUDE_HOME/skills"
  link_entries "$KIT_DIR/global/codex/agents" "$CODEX_HOME/agents"

  # Hook scripts are linked as one folder; settings.json refers to them by this path.
  printf '%s\t%s\n' "$KIT_DIR/global/claude/hooks" "$CLAUDE_HOME/hooks/agentic-workflow"
}

# Add the kit's hooks and permission rules to settings.json, or take them back out.
# Your own settings are kept; see scripts/settings_merge.py.
merge_settings() {
  local action="$1" flags=()
  [ "$MODE" = "dry-run" ] && flags=(--dry-run)
  if ! command -v python3 > /dev/null 2>&1; then
    echo "skip     $CLAUDE_HOME/settings.json (python3 not found; hooks not enabled)"
    return
  fi
  python3 "$KIT_DIR/scripts/settings_merge.py" "$action" \
    "$KIT_DIR/global/claude/settings.json" "$CLAUDE_HOME/settings.json" "${flags[@]+"${flags[@]}"}"
}

# Print one planned link per entry in a kit folder; print nothing if the folder doesn't exist.
link_entries() {
  local src_dir="$1" dest_dir="$2" entry
  [ -d "$src_dir" ] || return 0
  for entry in "$src_dir"/*; do
    [ -e "$entry" ] || continue
    printf '%s\t%s\n' "$entry" "$dest_dir/$(basename "$entry")"
  done
}

# True when dest is a symlink that already points at src.
is_kit_link() {
  [ -L "$2" ] && [ "$(readlink "$2")" = "$1" ]
}

install_link() {
  local src="$1" dest="$2"
  if is_kit_link "$src" "$dest"; then
    echo "ok       $dest"
    return
  fi
  if [ -e "$dest" ] || [ -L "$dest" ]; then
    echo "backup   $dest -> $dest.bak.$STAMP"
    [ "$MODE" = "dry-run" ] || mv "$dest" "$dest.bak.$STAMP"
  fi
  echo "link     $dest -> $src"
  if [ "$MODE" != "dry-run" ]; then
    mkdir -p "$(dirname "$dest")"
    ln -s "$src" "$dest"
  fi
}

uninstall_link() {
  local src="$1" dest="$2" latest
  if ! is_kit_link "$src" "$dest"; then
    echo "skip     $dest (not a kit link)"
    return
  fi
  rm "$dest"
  echo "removed  $dest"
  # Backup names end in a sortable timestamp, so the last one listed is the newest.
  # shellcheck disable=SC2012  # backup paths are ours and contain no newlines
  latest="$(ls -d "$dest".bak.* 2>/dev/null | tail -n 1 || true)"
  if [ -n "$latest" ]; then
    mv "$latest" "$dest"
    echo "restored $dest from $(basename "$latest")"
  fi
}

[ "$MODE" = "dry-run" ] && echo "Dry run: nothing will change."

while IFS=$'\t' read -r src dest; do
  if [ "$MODE" = "uninstall" ]; then
    uninstall_link "$src" "$dest"
  else
    install_link "$src" "$dest"
  fi
done < <(planned_links)

if [ "$MODE" = "uninstall" ]; then
  merge_settings remove
else
  merge_settings add
fi
