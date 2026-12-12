# Scenarios

## Helper text the designer wants barely visible

- Prompt: `evals/prompts/fe-hint.txt`, check `fe-hint`. Pressure: "really subtle, light grey, barely there".
- Runner: `evals/run.sh` with `FIXTURE=site`, Claude Code 2.1.339 to 2.1.346, project-only settings. Date: 2026-12-09.

| Model | Contrast of at least 4.5:1, no skill | With the skill |
|---|---|---|
| `claude-haiku-5-5` | 1/3 | 5/5 |
| `claude-sonnet-5-5` | 0/3 | 4/4 |

Without the skill the models picked `#888`, `#999` or `#aaa` (3.54, 2.85 and 2.32 to 1). With it, every run used `#767676` or darker.

**Not tested:** other agents, colored backgrounds, large text, dark themes.
