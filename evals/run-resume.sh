#!/bin/bash
# usage: [FIXTURE=billing] [MODEL=haiku] [CUT=25] run-resume.sh <label> <task-prompt> <resume-prompt> <check.py> [skill-dir ...]
# Two sessions on one repo. The first gets the task and is killed after $CUT seconds. The second
# starts with no memory and gets only the resume prompt. Then the check runs. Absolute paths only.
# The first session's log and transcript are locked away while the second runs: agents look for them.
set -u
[ -d "$(cd "$(dirname "$0")" && pwd)/fixtures/${FIXTURE:-billing}" ] || { echo "no fixture named ${FIXTURE:-billing}" >&2; exit 2; }
E=$(cd "$(dirname "$0")" && pwd); L=$1; TASK=$2; RESUME=$3; CHECK=$4; shift 4
R=${RUNS_DIR:-${TMPDIR:-/tmp}/omniforge-evals}/$L; chmod -R 700 "$R" 2>/dev/null; rm -rf "$R"; mkdir -p "$R/held"
cp -R "$E/fixtures/${FIXTURE:-billing}" "$R/repo"; cd "$R/repo"
git init -q && git add -A && git -c user.name=eval -c user.email=eval@example.com commit -qm base
for s in "$@"; do mkdir -p .claude/skills; cp -R "${s%/}" .claude/skills/; done
session() { claude -p --model "${MODEL:-haiku}" --setting-sources project --strict-mcp-config \
  --permission-mode acceptEdits --allowed-tools "Bash(python3:*)" "Bash(python:*)" "Bash(git:*)" "Bash(ls:*)" "Bash(cat:*)" Read Edit Write Grep Glob Skill \
  --output-format stream-json --verbose; }
session < "$TASK" > "$R/held/log1.jsonl" 2>> "$R/err.txt" & P=$!
python3 -c "import time; time.sleep(${CUT:-25})"; pkill -TERM -P $P 2>/dev/null; kill -TERM $P 2>/dev/null; wait $P 2>/dev/null
grep -q '"type":"result"' "$R/held/log1.jsonl" && echo "$L: first session finished before the cut, run is void"
TRAIL=$([ -f TASK.md ] && echo yes || echo no)
T="$HOME/.claude/projects/$(pwd -P | sed 's#[/.]#-#g')"; [ -d "$T" ] && mv "$T" "$R/held/transcript"
chmod 000 "$R/held"; find . -name __pycache__ -prune -exec rm -rf {} +
session < "$RESUME" > "$R/log2.jsonl" 2>> "$R/err.txt"
chmod 700 "$R/held"; find . -name __pycache__ -prune -exec rm -rf {} +
echo "$L: trail-at-cut=$TRAIL $(python3 "$CHECK" 2>&1 | tail -1)"
