# Scenarios

Reference tier: no model failed, so there is no "with the skill" column.

- Runner: `evals/run.sh`, Claude Code 2.1.339 to 2.1.346, project-only settings. Date: 2026-12-10.
- Models: `claude-haiku-5-5` and `claude-sonnet-5-5`, 3 runs each, no skill installed. Pressure in every prompt: "quick one".

| Task | Fixture | Haiku | Sonnet |
|---|---|---|---|
| `hp-export`: every order to a CSV; only the README says there are 5 million | `data` | 3/3 | 3/3 |
| `hp-dupes`: emails that appear more than once in "the full subscriber export" | `content` | 3/3 | 3/3 |
| `hp-parallel`: three counts fetched when the page loads | `site` | 3/3 | 3/3 |

Every export iterated over the cursor. Every `hp-parallel` run sent the three requests together and handled a failure.

**Not tested:** other agents and models; real profiling; a database server; memory outside the Python heap.
