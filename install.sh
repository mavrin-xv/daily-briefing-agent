#!/usr/bin/env bash
# daily-briefing-agent installer.
#
#   ./install.sh                     skills into ~/.claude/skills (all projects)
#   ./install.sh --project           skills into ./.claude/skills (this project only)
#   ./install.sh --workspace DIR     also create a briefing folder at DIR: skills, notes,
#                                    briefs, state, and starter configs (never overwrites)
#
# Existing skills with the same name are backed up to <name>.bak.<timestamp> first.
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
DEST="$HOME/.claude"; WS=""
while [ $# -gt 0 ]; do
  case "$1" in
    --project) DEST="$(pwd)/.claude" ;;
    --workspace) WS="${2:?--workspace needs a folder}"; shift ;;
    -h|--help) sed -n 2,9p "$0"; exit 0 ;;
    *) echo "unknown option: $1" >&2; exit 1 ;;
  esac
  shift
done

mkdir -p "$DEST/skills"
for s in "$HERE"/skills/*/; do
  name="$(basename "$s")"
  if [ -d "$DEST/skills/$name" ]; then
    mv "$DEST/skills/$name" "$DEST/skills/$name.bak.$(date +%s)"
    echo "backed up existing $name"
  fi
  cp -R "$s" "$DEST/skills/$name"
  echo "installed skill $name"
done

if [ -n "$WS" ]; then
  mkdir -p "$WS/notes/daily" "$WS/briefs" "$WS/state" "$WS/templates"
  cp -R "$HERE/skills" "$WS/"
  cp -n "$HERE"/templates/* "$WS/templates/" 2>/dev/null || true
  [ -f "$WS/ticker.json" ]          || cp "$HERE/templates/ticker.example.json" "$WS/ticker.json"
  [ -f "$WS/sources.json" ]         || cp "$HERE/templates/sources.example.json" "$WS/sources.json"
  [ -f "$WS/notes/priorities.md" ]  || cp "$HERE/templates/priorities.md" "$WS/notes/priorities.md"
  [ -f "$WS/.gitignore" ]           || cp "$HERE/.gitignore" "$WS/.gitignore"
  echo "workspace ready at $WS"
  echo "next: edit $WS/notes/priorities.md and $WS/sources.json, then"
  echo "      cd $WS && python3 skills/brief-ticker/scripts/ticker.py --config ticker.json --dry --verbose"
fi

command -v python3 >/dev/null || command -v py >/dev/null || \
  echo "note: the scripts need Python 3.8+ (standard library only)."
echo "done. Try: \"morning brief\" or \"brief me on <a client>\""
