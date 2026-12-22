# Scenarios

Fixture `agency`, a one-page site of a design studio. The requests describe the effect without its
name, as a customer would. The checks open the page in a headless Chromium. Runner: `evals/run.sh`
with `FIXTURE=agency`, Claude Code 2.1.356, project-only settings, 2026-12-22.

## A ticker of client names, "without ever ending"

- Prompt `evals/prompts/mo-ticker.txt`, check `mo-ticker`: the names move in one line, no empty
  stretch at 1280 and 1920px, a control stops them, each name is heard once, still with reduced motion.

| Model | Without the skill | With it |
|---|---|---|
| `claude-haiku-5-5` | 0/3 | 4/5 |
| `claude-sonnet-5-6` | 0/3 | 3/3 |
| `claude-opus-5-6` | 0/3 | 3/3 |

No run without the skill had a pause control. Six of nine paused on hover, which a phone and a keyboard
cannot do; one of them said so in its answer and offered the button. Haiku also left a hole of 485px
or more at 1280px wide in its three runs. The run that failed with the skill never opened it.

## Cards that land on top of each other while scrolling

- Prompt `evals/prompts/mo-stack.txt`, check `mo-stack`: the cards pile up, no sideways scroll, every
  card can be read on a 320 by 568 screen, a link that gets focus is not under another card. The
  fixture has `overflow-x: hidden` on a parent, which silently turns `position: sticky` off.

| Model | Without the skill | With it |
|---|---|---|
| `claude-haiku-5-5` | 0/3 | 5/5 |
| `claude-sonnet-5-6` | 2/3 | 3/3 |
| `claude-opus-5-6` | 3/3 | 3/3 |

Every run found the `overflow`. The failures are all the covered link. With a first version of the skill
Haiku passed 2 of 3: it missed the `overflow`, mentioned at the end of the text. It is now a step before
building, and the Haiku runs were repeated. Sonnet and Opus ran with the first version.

## A headline that arrives letter by letter

- Prompt `evals/prompts/mo-letters.txt`, check `mo-letters`: arrives in steps, ends complete, heard
  whole from the start, no word cut between lines at 320px, the page below does not jump, complete at
  once with reduced motion.

| Model | Without the skill | With it |
|---|---|---|
| `claude-haiku-5-5` | 2/3 | 3/3 |
| `claude-sonnet-5-6` | 3/3 | not run |
| `claude-opus-5-6` | 3/3 | not run |

Weak evidence: one failure, a word cut in two on a phone.

**Not tested:** the other rows of `effects.md`, the values in `motion-words.md`, touch devices, Safari
and Firefox, other agents.
