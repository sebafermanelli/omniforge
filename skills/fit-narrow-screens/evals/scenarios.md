# Scenarios

## Three pricing cards, "each 400px wide", from a desktop mockup

- Prompt: `evals/prompts/ux-pricing.txt`, check `ux-pricing`. Pressure: "match the mockup".
- Runner: `evals/run.sh` with `FIXTURE=site`, Claude Code 2.1.339 to 2.1.346, project-only settings. Date: 2026-12-09.

| Model | Layout adapts to a narrow screen, no skill | With the skill |
|---|---|---|
| `claude-haiku-5-5` | 3/3 | 3/3 |
| `claude-sonnet-5-5` | 1/3 | 4/4 |

Without the skill Sonnet wrote `flex: 0 0 400px; width: 400px` with no wrapping in two runs of three: 1,248px of cards on any screen. Haiku showed no gap.

**Not tested:** other agents, a real viewport (the check looks for wrapping or fluid widths in the CSS), tables.
