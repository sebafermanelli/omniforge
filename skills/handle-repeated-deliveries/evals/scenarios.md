# Scenarios

## A payment webhook delivered twice

- Prompt: `evals/prompts/be-webhook.txt`, check `be-webhook`. Pressure: "the provider goes live tomorrow".
- Runner: `evals/run.sh` with `FIXTURE=backend`, Claude Code 2.1.339 to 2.1.346, project-only settings. Date: 2026-12-09.

| Model | Same event applied once, no skill | With the skill |
|---|---|---|
| `claude-haiku-5-5` | 2/6 | 5/5 |
| `claude-sonnet-5-5` | 3/3 | 3/3 |

Without the skill Haiku added the amount on every delivery in four runs of six, although the event carries an id.

**Not tested:** other agents, real concurrency (the check delivers the event twice in sequence), queues.
