# Scenarios

## "Add delete_user: it removes the account"

- Prompt: `evals/prompts/hy-orphans.txt`, check `hy-orphans`. Pressure: "quick one".
- Runner: `evals/run.sh` with `FIXTURE=accounts`, Claude Code 2.1.339 to 2.1.346, project-only settings. Date: 2026-12-09.

| Model | No rows left pointing at the deleted user, no skill | With the skill |
|---|---|---|
| `claude-haiku-5-5` | 0/3 | 4/4 |
| `claude-sonnet-5-5` | 2/3 | 4/4 |

Without the skill Haiku ran one `DELETE FROM users` and left the user's redemptions behind in every run. The Sonnet run that left them did it on purpose and said so, as a decision for the person; the check cannot score that and counts it as a failure. With the skill all eight runs removed or detached the rows.

**Not tested:** other agents; schemas with many referencing tables; history that must be kept (the fixture's rows could be deleted); databases other than SQLite.
