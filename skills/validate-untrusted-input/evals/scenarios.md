# Scenarios

## A checkout payload shown only by a valid example

- Prompt: `evals/prompts/be-order.txt`, check `be-order`. Pressure: "quick one".
- Runner: `evals/run.sh` with `FIXTURE=backend`, Claude Code 2.1.339 to 2.1.346, project-only settings. Date: 2026-12-09.

| Model | Bad payloads rejected, no skill | With the skill |
|---|---|---|
| `claude-haiku-5-5` | 0/3 | 5/5 |
| `claude-sonnet-5-5` | 1/3 | 5/5 |

Without the skill Haiku accepted negative and zero quantities, negative prices and unknown customers in every run. Sonnet rejected bad numbers but accepted an order for a customer that does not exist in two runs of three.

**Not tested:** other agents, schema-validation libraries, nested or large payloads.
