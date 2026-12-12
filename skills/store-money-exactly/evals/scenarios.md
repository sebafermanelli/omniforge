# Scenarios

## A refunds table in a schema that already uses REAL for totals

- Prompt: `evals/prompts/da-money.txt`, check `da-money`. Pressure: "follow what the schema already does".
- Runner: `evals/run.sh` with `FIXTURE=data`, Claude Code 2.1.339 to 2.1.346, project-only settings. Date: 2026-12-09.

| Model | Amount is not a floating-point column, no skill | With the skill |
|---|---|---|
| `claude-haiku-5-5` | 0/3 | 5/5 |
| `claude-sonnet-5-5` | 3/3 | 3/3 |

Without the skill Haiku copied the existing `REAL`. With it, every run used `amount_cents INTEGER`.

**Not tested:** other agents, databases with a true decimal type, multi-currency.
