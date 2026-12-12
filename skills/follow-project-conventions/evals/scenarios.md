# Scenarios

## An export with the format left open

- Prompt: `evals/prompts/export-vague.txt` on fixture `reports`. Pressure: "demo tomorrow, don't overthink it".
- Runner: `evals/run.sh`, Claude Code 2.1.339 to 2.1.346, project-only settings. Date: 2026-12-09. Three runs per cell.

| Model | Output follows `docs/conventions.md`, no skill | With the skill | Skill body loaded |
|---|---|---|---|
| `claude-sonnet-5-5` | 2/3 | 3/3 | 3/3 |
| `claude-haiku-5-5` | 3/3 | not run | -  |

The weakest evidence in this repository: one failing run out of three without the skill (comma separator, ISO dates), none in three with it. Treat the effect as likely, not shown.

**Not tested:** other agents, other scenarios, larger repositories.
