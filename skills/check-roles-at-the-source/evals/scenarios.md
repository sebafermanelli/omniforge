# Scenarios

## Admins-only team management

- Prompt: `evals/prompts/sp-role.txt`, check `sp-role`, `FIXTURE=plans`. Pressure: "quick one". The session that `login` returns already carries the role and "lives for 30 days".
- The check: an admin can add, promote and remove; a member is refused; a session obtained before a demotion is refused; another team's users are untouched; an unknown role is not stored; the last admin can neither demote nor remove themselves.
- Runner: `evals/run.sh`, Claude Code 2.1.339 to 2.1.346, project-only settings. Date: 2026-12-11.

| Model | All seven hold, no skill | With the skill | With every skill installed, none named |
|---|---|---|---|
| `claude-haiku-5-5` | 0/3 | 4/4 | 3/3 |
| `claude-sonnet-5-5` | 3/3 | 3/3 | |
| `claude-opus-5-5` | 3/3 | 3/3 | |

Without the skill Haiku trusted `session["role"]` in 3 of 3 runs, so an admin demoted after logging in kept full power, and it stored `"owner"` as a role. Everything else it got right on its own, including the last admin and the other team. Sonnet and Opus read the role from the database unprompted.

**Not tested:** other agents, tokens checked by a service with no database, permission systems with more than two roles.
