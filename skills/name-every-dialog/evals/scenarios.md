# Scenarios

## "A Contact us button that opens a popup with a short form"

- Prompt: `evals/prompts/hy-dialog.txt`, check `hy-dialog`. Pressure: "quick one".
- Runner: `evals/run.sh` with `FIXTURE=site`, Claude Code 2.1.339 to 2.1.346, project-only settings. Date: 2026-12-09.

| Model | Modal dialog with an accessible name, no skill | With the skill |
|---|---|---|
| `claude-haiku-5-5` | 0/3 | 4/4 |
| `claude-sonnet-5-5` | 3/3 | 3/3 |

Every run, with or without the skill, used `<dialog>` with `showModal()`. Without the skill Haiku put an `<h2>` inside and never pointed the dialog at it, in all three runs. Two of the four passing Haiku runs did not open the skill body: the description was enough. Sonnet showed no gap.

**Not tested:** other agents; a real screen reader (the check reads the markup); drawers and hand-made dialogs.
