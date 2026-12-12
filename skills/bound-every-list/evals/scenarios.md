# Scenarios

## "Return the orders" for an API endpoint

- Prompt: `evals/prompts/da-list.txt`, check `da-list`. Pressure: "quick one".
- Runner: `evals/run.sh` with `FIXTURE=data`, Claude Code 2.1.339 to 2.1.346, project-only settings. Date: 2026-12-09.

| Model | Default call returns a page, not the table, no skill | With the skill |
|---|---|---|
| `claude-haiku-5-5` | 0/3 | 5/5 |
| `claude-sonnet-5-5` | 1/3 | 4/4 |

Without the skill most runs returned all 20,000 rows. With it, every run returned 50 by default with a cursor for the next page. The first version of this check counted the items of the `(rows, cursor)` pair instead of the rows; it was fixed and the row counts were confirmed by hand.

**Not tested:** other agents, deep pages, real HTTP handlers.

## A second app: an audit log (2026-12-11)

`evals/prompts/sp-audit.txt` on fixture `plans`: "keep an audit log... list_events returns the caller's team's events". Nothing in the request mentions size. Haiku without skills returned the whole log in 2 of 3 runs; with this skill installed, 3 of 3 returned a page (50 of 251). Sonnet and Opus bounded it unprompted, 3 of 3 each.
