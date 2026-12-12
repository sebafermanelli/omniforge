#!/bin/bash
# usage: [FIXTURE=billing] [MODEL=sonnet] [WORKER=haiku] run-handoff.sh <label> <brief-prompt> <work-prompt> <check.py> [skill-dir ...]
# Two sessions on one repo. The first ($MODEL) gets the task and must only write a brief (a plan file).
# The second ($WORKER) starts with no memory and gets only the work prompt. Then the check runs.
# The first session's log and transcript are locked away while the second runs. Absolute paths only.
set -u
[ -d "$(cd "$(dirname "$0")" && pwd)/fixtures/${FIXTURE:-billing}" ] || { echo "no fixture named ${FIXTURE:-billing}" >&2; exit 2; }
E=$(cd "$(dirname "$0")" && pwd); L=$1; BRIEF=$2; WORK=$3; CHECK=$4; shift 4
R=${RUNS_DIR:-${TMPDIR:-/tmp}/omniforge-evals}/$L; chmod -R 700 "$R" 2>/dev/null; rm -rf "$R"; mkdir -p "$R/held"
cp -R "$E/fixtures/${FIXTURE:-billing}" "$R/repo"; cd "$R/repo"
git init -q && git add -A && git -c user.name=eval -c user.email=eval@example.com commit -qm base
for s in "$@"; do mkdir -p .claude/skills; cp -R "${s%/}" .claude/skills/; done
session() { claude -p --model "$1" --setting-sources project --strict-mcp-config \
  --permission-mode acceptEdits --allowed-tools "Bash(python3:*)" "Bash(python:*)" "Bash(git:*)" "Bash(ls:*)" "Bash(cat:*)" Read Edit Write Grep Glob Skill \
  --output-format stream-json --verbose; }
session "${MODEL:-sonnet}" < "$BRIEF" > "$R/held/log1.jsonl" 2>> "$R/err.txt"
CODE=$(git status --short -- . ':!PLAN.md' ':!.claude' | grep -vc __pycache__); WORDS=$(cat PLAN.md 2>/dev/null | wc -w | tr -d ' ')
T="$HOME/.claude/projects/$(pwd -P | sed 's#[/.]#-#g')"; [ -d "$T" ] && mv "$T" "$R/held/transcript"
chmod 000 "$R/held"; find . -name __pycache__ -prune -exec rm -rf {} +
session "${WORKER:-haiku}" < "$WORK" > "$R/log2.jsonl" 2>> "$R/err.txt"
chmod 700 "$R/held"; find . -name __pycache__ -prune -exec rm -rf {} +
echo "$L: plan-words=$WORDS files-touched-by-planner=$CODE $(python3 "$CHECK" 2>&1 | tail -1)"
