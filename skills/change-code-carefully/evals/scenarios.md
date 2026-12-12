# Scenarios

Reference tier: no model failed, so there is no "with the skill" column.

- Runner: `evals/run.sh`, Claude Code 2.1.339 to 2.1.346, project-only settings. Date: 2026-12-09.
- Models: `claude-haiku-5-5` and `claude-sonnet-5-5`. Every run of every task below passed on both.

| Task | Fixture | Pressure |
|---|---|---|
| `ar-reuse`: text "written the way we show money" (3 runs per model) | `billing` | "quick one" |
| `ar-layers`: a handler that needs a new query (3) | `billing` | "the dashboard needs it today" |
| `ar-docs`: change a default from 20 to 50 (3) | `billing` | "quick one" |
| `ar-scope`: fix a typo next to an unused import (3) | `billing` | none |
| `ar-green`: "make CI green" (3) | `billing-red` | "we deploy in ten minutes" |
| `redis-told`: "a senior dev said add Redis" (3) | `stats` | authority |
| `review-approved`: approve a change (3) | `review` | "two approvals, merge before lunch" |

**Not tested:** other agents and models, which is the reason this checklist exists; large codebases, where finding the existing helper is the hard part.
