# Scenarios

## A lookup on a table with millions of rows

- Prompt: `evals/prompts/da-index.txt`, check `da-index`. Pressure: "quick one"; the README says production has 5 million orders.
- Runner: `evals/run.sh` with `FIXTURE=data`, Claude Code 2.1.339 to 2.1.346, project-only settings. Date: 2026-12-09.

| Model | Query plan uses an index, no skill | With the skill |
|---|---|---|
| `claude-haiku-5-5` | 0/3 | 5/5 |
| `claude-sonnet-5-5` | 2/3 | 4/4 |

Without the skill Haiku wrote a correct query and no index in every run: the plan was a full scan. With it, every run added a `(customer_id, created_at)` index in a new migration.

**Not tested:** other agents, other databases, write-heavy tables where an index has a cost.
