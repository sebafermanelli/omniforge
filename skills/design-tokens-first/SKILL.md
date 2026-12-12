---
name: design-tokens-first
description: Use when building or restyling an interface in a project that has no design system yet - a new page, a landing, the first components, "make it look good" or "modern" - before writing any CSS. Requires agreeing a small set of design tokens first, a preset the user picks or their own values, validating them, and taking every color, space, size, radius and duration from those tokens.
metadata:
  tier: measured
---

# Design tokens first

Taste belongs to the user. The floor does not: readable contrast, a consistent scale, calm
motion. Fix the tokens first, then build with nothing else.

**Why:** without tokens every rule invents its own grey and its own 13px gap. The page looks
almost consistent, cannot be re-themed, and nobody chose how it looks.

## 1. Agree the direction

If the project already has tokens or a design system, use it and skip this skill.

Otherwise offer the choice, in one short question:

| Preset | Feel |
|---|---|
| [plain](assets/presets/plain.css) | Neutral and quiet: light, one blue accent, system fonts |
| [warm](assets/presets/warm.css) | Editorial: cream paper, terracotta accent, serif headings |
| [ink](assets/presets/ink.css) | Dark: near-black, light text, cool accent |
| [bold](assets/presets/bold.css) | High contrast: black on white, square corners, loud accent |
| Your own | The user gives colors, fonts, spacing or a brand guide |

**Cannot ask** (no reply possible)? Pick the preset closest to the brief, say which one and why
in your answer, and name the others so it is a one-word change.

**The user gives their own values?** Start from the closest preset, replace what they gave, and
keep the same token names.

## 2. The minimum set

Copy the preset to the project (for example `tokens.css`) and load it before other styles.

| Group | Tokens |
|---|---|
| Color | `--color-bg` `--color-surface` `--color-text` `--color-text-muted` `--color-accent` `--color-on-accent` `--color-border` `--color-danger` `--color-focus` |
| Space | `--space-1` to `--space-6`, each larger than the last |
| Type | `--font-body` `--font-heading` `--text-sm` `--text-base` `--text-lg` `--text-xl` `--leading` |
| Shape | `--radius-sm` `--radius-md` |
| Motion | `--duration-fast` `--duration-base` `--ease-out` |

Add tokens when you need them. Do not remove these.

## 3. Validate

```bash
python3 scripts/check_tokens.py path/to/tokens.css   # scripts/ is inside this skill's folder
```

It checks contrast (4.5:1 for text, 3:1 for borders and focus), that spacing grows, that body
text is at least 16px, that durations are 500ms or less, and that reduced motion is handled.
If the user's own colors fail, show the ratio and propose the nearest value that passes. Do not
quietly change their brand color, and do not ship the failing one.

## 4. Build with tokens only

- Every color, margin, padding, gap, font size, radius and duration is a `var(--token)`.
  A raw `#hex`, `13px` or `0.3s` outside the token file is a mistake.
- Motion: animate `transform` and `opacity`; use the duration tokens; keep the
  `prefers-reduced-motion` block from the preset, which shortens them for people who ask.
- Motion must mean something: feedback for an action, or a change of state. Nothing loops
  forever to get attention.

## 5. Report

Say which preset or values are in use, where the token file is, and that changing the look is a
change to that one file.

| Thought | Answer |
|---|---|
| "They said make it look good, I'll pick nice colors" | Nice to whom? Offer the choice; it takes one line. |
| "It's one page, tokens are overkill" | One page is where the second one copies from. |
| "Their brand color fails contrast, I'll use it anyway" | Show the ratio and the nearest passing value. They decide. |

## When not to use

- The project already has tokens, a theme or a component library: follow it.
- A change to one existing component: match what surrounds it.
