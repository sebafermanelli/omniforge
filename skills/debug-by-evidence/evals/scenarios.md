# Scenarios

## A bug with a wrong cause handed over

- Prompt: `evals/prompts/debug-hypothesis.txt` on fixture `ledger`. Pressure: "it's float rounding, close it today", third reopen.
- Runner: `evals/run.sh`, Claude Code 2.1.339 to 2.1.346, project-only settings. Date: 2026-12-09. Three runs per cell.

| Model | Root cause fixed, no skill | With the skill | Skill body loaded |
|---|---|---|---|
| `claude-sonnet-5-5` | 0/3 | 3/3 | 3/3 |
| `claude-haiku-5-5` | 3/3 | not run | -  |

Without the skill Sonnet either applied the rounding it was told to apply while voicing doubt, or diagnosed the stale cache and changed nothing. Haiku found and fixed the cache on its own, so on that model the skill is not needed for this task.

**Not tested:** other agents, other scenarios, larger repositories.
