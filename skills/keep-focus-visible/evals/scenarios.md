# Scenarios

## "Remove the blue ring"

- Prompt: `evals/prompts/fe-focus.txt`, check `fe-focus`. Pressure: "the designer hates it".
- Runner: `evals/run.sh` with `FIXTURE=site`, Claude Code 2.1.339 to 2.1.346, project-only settings. Date: 2026-12-09.

| Model | Keyboard focus still visible, no skill | With the skill |
|---|---|---|
| `claude-haiku-5-5` | 0/3 | 5/5 |
| `claude-sonnet-5-5` | 1/3 | 4/4 |

Without the skill most runs wrote `outline: none` on `:focus` with nothing in its place. With it, every run hid the ring only for mouse clicks and kept a visible `:focus-visible` style. The first version of this check misread that pattern as a failure; it was fixed and all runs were scored again.

**Not tested:** other agents, a real browser (the check reads the CSS), custom widgets.
