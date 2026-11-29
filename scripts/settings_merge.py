"""Merge the kit's Claude Code settings into your own settings.json, or take them back out.

Your settings are never replaced. `add` appends only the permission rules and hook groups the
kit needs that aren't already there; `remove` deletes exactly those and nothing else. Before
changing an existing file it is copied to settings.json.bak.<timestamp>.

Usage:
    python3 scripts/settings_merge.py add KIT_SETTINGS TARGET [--dry-run]
    python3 scripts/settings_merge.py remove KIT_SETTINGS TARGET [--dry-run]
"""

import argparse
import json
import shutil
import sys
import time
from pathlib import Path

PERMISSION_LISTS = ("allow", "ask", "deny")


def merge(target, kit):
    """Add the kit's permission rules and hook groups to target, skipping ones already present.

    Args:
        target: The user's settings, changed in place.
        kit: The kit's settings fragment.

    Returns:
        A list of human-readable descriptions of what was added.
    """
    changes = []
    for name in PERMISSION_LISTS:
        for rule in kit.get("permissions", {}).get(name, []):
            rules = target.setdefault("permissions", {}).setdefault(name, [])
            if rule not in rules:
                rules.append(rule)
                changes.append(f"permissions.{name} += {rule}")
    for event, groups in kit.get("hooks", {}).items():
        existing = target.setdefault("hooks", {}).setdefault(event, [])
        for group in groups:
            if group not in existing:
                existing.append(group)
                changes.append(f"hooks.{event} += {group['hooks'][0]['command']}")
    return changes


def unmerge(target, kit):
    """Remove exactly the kit's permission rules and hook groups from target.

    Args:
        target: The user's settings, changed in place.
        kit: The kit's settings fragment.

    Returns:
        A list of human-readable descriptions of what was removed.
    """
    changes = []
    permissions = target.get("permissions", {})
    for name in PERMISSION_LISTS:
        rules = permissions.get(name, [])
        for rule in kit.get("permissions", {}).get(name, []):
            if rule in rules:
                rules.remove(rule)
                changes.append(f"permissions.{name} -= {rule}")
        if name in permissions and not rules:
            del permissions[name]
    if "permissions" in target and not permissions:
        del target["permissions"]
    hooks = target.get("hooks", {})
    for event, groups in kit.get("hooks", {}).items():
        existing = hooks.get(event, [])
        for group in groups:
            if group in existing:
                existing.remove(group)
                changes.append(f"hooks.{event} -= {group['hooks'][0]['command']}")
        if event in hooks and not existing:
            del hooks[event]
    if "hooks" in target and not hooks:
        del target["hooks"]
    return changes


def main():
    """Parse arguments, apply the merge or removal, and write the result."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("action", choices=["add", "remove"])
    parser.add_argument("kit_settings", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    kit = json.loads(args.kit_settings.read_text())
    exists = args.target.exists()
    try:
        target = json.loads(args.target.read_text()) if exists else {}
    except json.JSONDecodeError as error:
        print(f"skip     {args.target} is not valid JSON ({error}); fix it and re-run", file=sys.stderr)
        return 1

    changes = merge(target, kit) if args.action == "add" else unmerge(target, kit)
    if not changes:
        print(f"ok       {args.target}")
        return 0
    for change in changes:
        print(f"settings {change}")
    if args.dry_run:
        return 0
    if exists:
        backup = args.target.with_name(f"{args.target.name}.bak.{time.strftime('%Y%m%d-%H%M%S')}")
        shutil.copy2(args.target, backup)
        print(f"backup   {args.target} -> {backup}")
    args.target.parent.mkdir(parents=True, exist_ok=True)
    args.target.write_text(json.dumps(target, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
