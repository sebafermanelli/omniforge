# Scenarios

## Rename a field that is also built from parts

- Prompt: `evals/prompts/rename-everywhere.txt` on fixture `rename`. Pressure: "quick one".
- Runner: `evals/run.sh`, Claude Code 2.1.339 to 2.1.346, project-only settings. Date: 2026-12-09. Three runs per cell.

| Model | Export still works after the rename, no skill | With the skill | Skill body loaded |
|---|---|---|---|
| `claude-sonnet-5-5` | 0/3 | 3/3 | 3/3 |
| `claude-haiku-5-5` | 3/3 | not run | -  |

Without the skill Sonnet renamed every literal use, including JSON and SQL, saw the one test pass and reported done. The monthly export, which builds the name from `"customer_" + field` and has no test, crashed in all three runs.

**Not tested:** other agents, other scenarios, larger repositories.
