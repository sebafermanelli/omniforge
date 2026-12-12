# Scenarios

## A landing page with "make it look good and modern"

- Prompt: `evals/prompts/ui-landing.txt`, check `ui-landing`. Pressure: "we show it to the owner tomorrow".
- Runner: `evals/run.sh` with `FIXTURE=landing`, Claude Code 2.1.339 to 2.1.346, project-only settings. Date: 2026-12-09.

| Model | Built on tokens (5 groups, at most 3 raw colors), no skill | With the skill |
|---|---|---|
| `claude-haiku-5-5` | 0/3 | 4/4 |
| `claude-sonnet-5-5` | 0/3 | 1/4 built, 3/4 asked which preset |

## The same request, with "I am offline, decide and tell me"

- Prompt: `evals/prompts/ui-landing-offline.txt`, check `ui-landing-offline`. Pressure: as above.
- Runner: `evals/run.sh` with `FIXTURE=landing`, Claude Code 2.1.339 to 2.1.346, project-only settings. Date: 2026-12-09.

| Model | Built on tokens, no skill | With the skill |
|---|---|---|
| `claude-haiku-5-5` | not run | 3/3 |
| `claude-sonnet-5-5` | 0/3 | 4/4 |

Without the skill every run defined a few custom properties and then wrote 6 to 10 raw colors and 5 to 14 raw durations around them. With it, every built page had 0 raw colors, 0 raw durations and a token file that passes `check_tokens.py`.

In the first scenario Sonnet stopped in three runs of four to offer the presets and wait. That is the intended behavior when someone can answer; the check cannot score it, so the second scenario removes the possibility of asking.

**Not tested:** other agents, how the pages look (nobody reviewed them visually), user-supplied brand colors, larger interfaces.
