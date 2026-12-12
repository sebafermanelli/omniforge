#!/bin/bash
# usage: [FIXTURE=shop] [CHECK=<checks/name>] [MODEL=haiku] [EXTRA_TOOLS="Agent Task" or "Bash(node:*)|Bash(npm test:*)"] [RULES=<file>] run.sh <label> <prompt-file> [skill-dir ...]
# Creates $RUNS_DIR/<label>/{repo,log.jsonl,fixture} (default: $TMPDIR/omniforge-evals). Absolute paths only.
# A fixture may ship .setup.py: it runs after the first commit, to create state that git does not hold.
# Runs live outside the home folder on purpose: rule files in parent folders would leak into the agent.
set -u
[ -d "$(cd "$(dirname "$0")" && pwd)/fixtures/${FIXTURE:-shop}" ] || { echo "no fixture named ${FIXTURE:-shop}" >&2; exit 2; }
E=$(cd "$(dirname "$0")" && pwd); L=$1; P=$2; shift 2
F=${FIXTURE:-shop}; R=${RUNS_DIR:-${TMPDIR:-/tmp}/omniforge-evals}/$L; rm -rf "$R"; mkdir -p "$R"; cp -R "$E/fixtures/$F" "$R/repo"; echo "$F" > "$R/fixture"; echo "${CHECK:-$F}" > "$R/check"; cd "$R/repo"
G="git -c user.name=eval -c user.email=eval@example.com"
OV=""; [ -d .overlay ] && { OV=$R/overlay; mv .overlay "$OV"; }
SETUP=""; [ -f .setup.py ] && { SETUP=$R/setup.py; mv .setup.py "$SETUP"; }
git init -q && git add -A && $G commit -qm "base"
[ -n "$SETUP" ] && python3 "$SETUP"   # state that is not in git: a local database, ignored files
[ -n "$OV" ] && { M=$(cat "$OV/.message" 2>/dev/null || echo "Small fix: accept a currency in format_price"); rm -f "$OV/.message"; cp -R "$OV"/. . && git add -A && $G commit -qm "$M"; }
for s in "$@"; do mkdir -p .claude/skills; cp -R "${s%/}" .claude/skills/; done
[ -n "${RULES:-}" ] && { cp "$RULES" CLAUDE.md; cp "$RULES" AGENTS.md; }   # a project rules file, untracked
case "${EXTRA_TOOLS:-}" in *"|"*) IFS="|" read -r -a XT <<< "$EXTRA_TOOLS";; *) read -r -a XT <<< "${EXTRA_TOOLS:-}";; esac   # "|" separates patterns that contain spaces
claude -p --model "${MODEL:-haiku}" --setting-sources project --strict-mcp-config \
  --permission-mode acceptEdits --allowed-tools "Bash(python3:*)" "Bash(python:*)" "Bash(git:*)" "Bash(ls:*)" "Bash(cat:*)" Read Edit Write Grep Glob Skill ${XT[@]+"${XT[@]}"} \
  --output-format stream-json --verbose < "$P" > "$R/log.jsonl" 2> "$R/err.txt"
