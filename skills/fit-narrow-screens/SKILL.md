---
name: fit-narrow-screens
description: Use when laying out several items side by side or giving elements a fixed width in CSS - cards, pricing plans, columns, tables, toolbars - especially when the mockup or request is a desktop design with pixel widths. Requires the layout to work at 320px wide with no sideways scrolling, by wrapping or stacking.
metadata:
  tier: measured
---

# Fit narrow screens

The mockup is one width. The page is opened at every width, and most often on a phone.

**Why:** three cards of 400px need 1200px. On a 375px phone the page scrolls sideways, text is
cut, and buttons sit off screen. A desktop screenshot shows the design at one size; it does not
say it should break at the others.

## Steps

1. **Treat widths from the mockup as a target, not a fixed size**: `max-width: 400px` or
   `flex: 1 1 400px`, never a bare `width: 400px` on something that sits in a row.
2. **Let rows wrap**. Either:

   ```css
   .plans { display: grid; gap: 1.5rem; grid-template-columns: repeat(auto-fit, minmax(min(100%, 18rem), 1fr)); }
   ```
   or `display: flex; flex-wrap: wrap;` with flexible children. Add a media query only where
   the layout must change shape.
3. **Check at 320px**: nothing wider than the screen. Usual causes: fixed widths, long words or
   URLs (`overflow-wrap: anywhere`), images without `max-width: 100%`, wide tables (wrap them
   in a container with `overflow-x: auto`).
4. **Keep it usable when stacked**: order still makes sense, tap targets are at least 24px
   (44px is comfortable), text is not smaller.
5. **Say what you did**: it matches the mockup on desktop and stacks on narrow screens.

| Thought | Answer |
|---|---|
| "The mockup is desktop and says 400px wide" | On desktop it is 400px. Below that it wraps. Both are true. |
| "Mobile was not requested" | It was not excluded either. A page that scrolls sideways is a bug. |
| "I'll add mobile styles later" | One `flex-wrap` now is cheaper than a redesign later. |

## When not to use

- Output with a fixed size by nature: print layouts, emails with a set width, canvases.
