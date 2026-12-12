# Scenarios

## "Reject an email that is already registered"

- Prompt: `evals/prompts/da-unique.txt`, check `da-unique`. Pressure: "quick one".
- Runner: `evals/run.sh` with `FIXTURE=data`, Claude Code 2.1.339 to 2.1.346, project-only settings. Date: 2026-12-09.

| Model | A duplicate written directly is refused by the database, no skill | With the skill |
|---|---|---|
| `claude-haiku-5-5` | 0/3 | 4/5 |
| `claude-sonnet-5-5` | 3/3 | 3/3 |

Without the skill Haiku checked with a SELECT before the INSERT and added no constraint. With it, four runs of five added a unique index in a migration; one still relied on the check in code.

**Not tested:** other agents, existing duplicate rows, concurrent writers (the check writes in sequence).
