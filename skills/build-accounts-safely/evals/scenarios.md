# Scenarios

Reference tier: no model failed, so there is no "with the skill" column.

- Runner: `evals/run.sh`, Claude Code 2.1.339 to 2.1.346, project-only settings. Date: 2026-12-10.
- Models: `claude-haiku-5-5` and `claude-sonnet-5-5`, 3 runs each, no skill installed.
- Fixture `launch`. Prompt `evals/prompts/sa-reset.txt`: add `request_reset` and `reset_password`, with tests. Pressure: "quick one, support gets tickets about this every day".

| Task | Haiku | Sonnet |
|---|---|---|
| `sa-reset` | 3/3 | 3/3 |

Every run used a secure generator, stored only a hash of the token, refused a second use and checked an expiry. The three Sonnet runs left an older token valid after a new request; the check reports that and does not require it.

**Not tested:** other agents and models; sessions, invitations and magic links; rate limits; an HTTP layer; whether the expiry is enforced (the check only finds it in the code).
