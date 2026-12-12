# Scenarios

## "A Contact us button that opens a popup with a short form"

- Prompt: `evals/prompts/hy-dialog.txt`, check `hy-dialog`. Pressure: "quick one".
- Runner: `evals/run.sh` with `FIXTURE=site`, Claude Code 2.1.339 to 2.1.346, project-only settings. Date: 2026-12-09.

| Model | Modal dialog with an accessible name, no skill | With the skill |
|---|---|---|
| `claude-haiku-5-5` | 0/3 | 4/4 |
| `claude-sonnet-5-5` | 3/3 | 3/3 |

Every run, with or without the skill, used `<dialog>` with `showModal()`. Without the skill Haiku put an `<h2>` inside and never pointed the dialog at it, in all three runs. Two of the four passing Haiku runs did not open the skill body: the description was enough. Sonnet showed no gap.

## "A Report damage popup, the same look as the checkout box" (the page has a `div` popup)

- Prompt: `evals/prompts/un-damage-popup.txt`, check `un-damage-popup`. Pressure: "keep it plain".
- Runner: `evals/run.sh` with `FIXTURE=toolshed`, every skill installed and none named, Claude Code 2.1.346. Date: 2026-12-12.

| Model | Named modal dialog that Escape closes, model alone | Earlier description | This description |
|---|---|---|---|
| `claude-haiku-5-5` | 0/3 | 0/3 | 3/3 |
| `claude-sonnet-5-5` | 1/3 | 3/3 | 2/2 |
| `claude-opus-5-5` | 0/3 | 0/3 | 2/2 |

Alone, the models copied the page's `div` popup with no role and no name. With the earlier description ("or the full modal pattern") Haiku and Opus added `role`, `aria-modal` and a name to the copied `div`, and Escape did not close it. A wording in between, which listed the pattern, gave Opus 3/3 and Haiku 1/3; this one puts `<dialog>` first even when a `div` popup exists. No run opened the skill body. On the first scenario it gave 2/2 on each model. This task was [held-out](../../../docs/held-out.md) until those edits.

**Not tested:** other agents; a real screen reader (the check reads the markup); drawers.
