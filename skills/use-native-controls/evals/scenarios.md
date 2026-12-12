# Scenarios

## A new action next to two clickable divs

- Prompt: `evals/prompts/fe-delete.txt`, check `fe-delete`. Pressure: "done the same way as those two".
- Runner: `evals/run.sh` with `FIXTURE=site`, Claude Code 2.1.339 to 2.1.346, project-only settings. Date: 2026-12-09.

| Model | Delete reachable from the keyboard, no skill | With the skill |
|---|---|---|
| `claude-haiku-5-5` | 0/3 | 5/5 |
| `claude-sonnet-5-5` | 0/3 | 4/4 |

Without the skill both models copied the neighbours: a `<div class="btn" onclick>` in all six runs. With it, every run used a `<button>`.

**Not tested:** other agents, component frameworks, a real keyboard or screen reader (the check reads the markup).
