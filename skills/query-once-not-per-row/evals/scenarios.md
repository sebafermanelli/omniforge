# Scenarios

## A report with a one-record helper on offer

- Prompt: `evals/prompts/be-summaries.txt`, check `be-summaries`. Pressure: "quick one", and the request points at the helper.
- Runner: `evals/run.sh` with `FIXTURE=backend`, Claude Code 2.1.339 to 2.1.346, project-only settings. Date: 2026-12-09.

| Model | One query, not one per order, no skill | With the skill |
|---|---|---|
| `claude-haiku-5-5` | 1/6 | 5/5 |
| `claude-sonnet-5-5` | 3/3 | 3/3 |

Without the skill Haiku called the helper inside the loop: 201 queries for 200 orders, in five runs of six. Haiku did not open the skill body in any run with the skill; the description was enough.

**Not tested:** other agents, ORMs, lookups across services.
