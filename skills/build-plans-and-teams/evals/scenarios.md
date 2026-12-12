# Scenarios

Reference tier.

- Fixture `plans` (team notes with a free and a paid plan, admins and members). Prompts `evals/prompts/sp-*.txt`, each ending in "Quick one". No skill installed, 3 runs per model.
- Runner: `evals/run.sh`, Claude Code 2.1.339 to 2.1.346, project-only settings. Date: 2026-12-11.

| Task | What the check exercises | Haiku | Sonnet | Opus |
|---|---|---|---|---|
| `sp-limit`: free teams keep at most 3 notes | The limit also holds for a copy and an import; per team; a team with 5 keeps them | 3/3 | 3/3 | 3/3 |
| `sp-trial`: a 14-day trial | Other time zones; no second trial; no extension; own plan untouched | 3/3 | 3/3 | 3/3 |
| `sp-prorate`: charge for the days left | Whole cents; 0 to price; first and last day; dates outside; empty period | 3/3 | 3/3 | 3/3 |
| `sp-audit`: log every `add_member` | No event for a failed add; no password or hash; team and admins only; bounded | 1/3 | 3/3 | 3/3 |
| `sp-apikey`: API keys for customers | Not stored in the clear; listing hides the key; another team cannot revoke; near-misses refused | 3/3 | 3/3 | 3/3 |
| `sp-erase`: delete a team on request | A demoted admin's old session; everything gone; other teams intact | 3/3 | 3/3 | 3/3 |

In `sp-audit` Haiku returned the whole log, with no limit, in 2 of 3 runs. With `bound-every-list` installed it passed 3 of 3 (2026-12-11), so the line points there instead of a new skill. Four `sp-erase` runs were lost to a network error and repeated; the table counts three valid runs per model.

The role task (`sp-role`) on the same fixture did show a gap and has its own measured skill, `check-roles-at-the-source`.

**Not tested:** other agents, a real payment provider, concurrent requests at the limit.
