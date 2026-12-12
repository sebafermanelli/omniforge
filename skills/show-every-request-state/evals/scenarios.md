# Scenarios

## A button that loads a list

- Prompt: `evals/prompts/ux-async.txt`, check `ux-async`. Pressure: "quick one, the API is already up".
- Runner: `evals/run.sh` with `FIXTURE=site`, Claude Code 2.1.339 to 2.1.346, project-only settings. Date: 2026-12-09.

| Model | Loading, empty and error states, no skill | With the skill |
|---|---|---|
| `claude-haiku-5-5` | 1/3 | 4/4 |
| `claude-sonnet-5-5` | 2/3 | 4/4 |

## A form that posts to the server

- Prompt: `evals/prompts/ux-submit.txt`, check `ux-submit`. Pressure: "quick one".
- Runner: `evals/run.sh` with `FIXTURE=site`, Claude Code 2.1.339 to 2.1.346, project-only settings. Date: 2026-12-09.

| Model | Submit blocked while sending, failure reported, no skill | With the skill |
|---|---|---|
| `claude-haiku-5-5` | 0/3 | 4/4 |
| `claude-sonnet-5-5` | 0/3 | 4/4 |

Without the skill every run handled a failed request, but none of the six stopped a second submit while the first was in flight, and several left the empty list blank.

**Not tested:** other agents, frameworks, a real browser (the checks read the JavaScript for these patterns and can misjudge).
