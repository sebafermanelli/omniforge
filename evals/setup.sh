#!/bin/bash
# usage: setup.sh <fixture> <dest-dir> [skill-dir ...]
# Copies a fixture into <dest-dir> as a fresh git repository, ready for any agent to work in.
# Skills are copied to .claude/skills/ and .agents/skills/, the two folders agents read.
set -eu
E=$(cd "$(dirname "$0")" && pwd); F=$1; D=$2; shift 2
SKILLS=(); for s in "$@"; do [ -d "$s" ] || { echo "no skill folder at $s" >&2; exit 2; }; SKILLS+=("$(cd "$s" && pwd)"); done
[ -d "$E/fixtures/$F" ] || { echo "no fixture named $F" >&2; exit 2; }
[ -e "$D" ] && { echo "$D already exists" >&2; exit 2; }
mkdir -p "$(dirname "$D")"; cp -R "$E/fixtures/$F" "$D"; cd "$D"
G="git -c user.name=eval -c user.email=eval@example.com"
OV=""; [ -d .overlay ] && { OV=$(mktemp -d); cp -R .overlay/. "$OV"; rm -rf .overlay; }
SETUP=""; [ -f .setup.py ] && { SETUP=$(mktemp); mv .setup.py "$SETUP"; }
git init -q && git add -A && $G commit -qm "base"
[ -n "$SETUP" ] && { python3 "$SETUP"; rm -f "$SETUP"; }   # state that is not in git
if [ -n "$OV" ]; then
  M=$(cat "$OV/.message" 2>/dev/null || echo "Small fix: accept a currency in format_price"); rm -f "$OV/.message"
  cp -R "$OV"/. . && git add -A && $G commit -qm "$M"; rm -rf "$OV"
fi
for s in ${SKILLS[@]+"${SKILLS[@]}"}; do for d in .claude/skills .agents/skills; do mkdir -p "$d"; cp -R "$s" "$d/"; done; done
echo "$D"
