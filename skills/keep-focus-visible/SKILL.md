---
name: keep-focus-visible
description: Use when changing how focus looks in CSS - removing or restyling the outline or "blue ring" on buttons, links or inputs, or adding outline none or outline 0 - including when a designer asks to remove it. Requires that keyboard focus stays clearly visible, hiding the ring only for mouse clicks.
metadata:
  tier: measured
---

# Keep focus visible

The ring is how someone using a keyboard knows where they are. Remove it and the page still
works, for people who can point.

**Why:** `outline: none` with nothing in its place makes Tab navigation blind. What designers
dislike is the ring showing after a mouse click, and that can be removed on its own.

## Steps

1. **Split mouse from keyboard** with `:focus-visible`, which matches keyboard focus:

   ```css
   button:focus:not(:focus-visible),
   a:focus:not(:focus-visible) { outline: none; }

   button:focus-visible,
   a:focus-visible { outline: 2px solid var(--focus-ring, #0b57d0); outline-offset: 2px; }
   ```
2. **Make the keyboard style fit the brand**: its color and shape are free, as long as it is
   clearly visible against the background (aim for 3:1 against what is next to it).
3. **Never ship a bare `outline: none` or `outline: 0`** on `:focus`, on `:focus-visible`, on the
   element itself or on `*`.
4. **Cover every interactive element**, including custom ones that share the look.
5. **Say what you did**: the ring no longer shows on click; keyboard focus keeps a visible style.
6. **Check with Tab** through the page.

| Thought | Answer |
|---|---|
| "They asked me to remove it" | They asked to stop seeing it when they click. That is done. |
| "I'll remove it and mention the accessibility risk" | Then it ships broken with a note. Do the split. |
| "Hover styles are enough" | Hover needs a pointer. |

## When not to use

- Elements that cannot receive focus.
