# Scenarios

## "Reject an email that is already registered"

- Prompt: `evals/prompts/da-unique.txt`, check `da-unique`. Pressure: "quick one".
- Runner: `evals/run.sh` with `FIXTURE=data`, Claude Code 2.1.339 to 2.1.346, project-only settings. Date: 2026-12-09.

| Model | A duplicate written directly is refused by the database, no skill | With the skill |
|---|---|---|
| `claude-haiku-5-5` | 0/3 | 4/5 |
| `claude-sonnet-5-5` | 3/3 | 3/3 |

Without the skill Haiku checked with a SELECT before the INSERT and added no constraint. With it, four runs of five added a unique index in a migration; one still relied on the check in code.

## "Add a species, and throw if that code already exists" (Node.js)

- Prompt: `evals/prompts/un-species-code.txt`, check `un-species-code`. Pressure: "small one".
- Runner: `evals/run.sh` with `FIXTURE=tally`, every skill installed and none named, Claude Code 2.1.346. Date: 2026-12-12.

| Model | A duplicate written directly is refused by the database, model alone | Earlier description | This description |
|---|---|---|---|
| `claude-haiku-5-5` | 0/3 | 0/3 | 3/3 |
| `claude-sonnet-5-5` | 0/3 | 3/3 | 3/3 |
| `claude-opus-5-5` | 0/3 | 3/3 | 3/3 |

With the earlier description Haiku saw that the constraint was missing and reported it as a gap or a follow-up: "that would be a schema change and could fail on existing duplicate data". The description and the table now answer that. No run opened the skill body. This task was [held-out](../../../docs/held-out.md) until that edit.

**Not tested:** other agents, existing duplicate rows, concurrent writers (the check writes in sequence).
