---
name: use-native-controls
description: Use when adding a button, action, toolbar item, menu item, toggle, tab or link to HTML or JSX - also when the request says "same as the others" or "done the same way" and the others are a div or span with an onclick. Requires a real button for actions and a real link for navigation, even when the neighbours are not - a clickable div cannot be reached or pressed from the keyboard.
metadata:
  tier: measured
---

# Use native controls

A `<div onclick>` works with a mouse. A `<button>` also works with a keyboard, a screen reader,
voice control and a switch, for free.

**Why:** a div is not focusable, does not fire on Enter or Space, and is announced as plain text.
People who do not use a mouse cannot reach it at all. Copying the neighbour copies the bug.

## Steps

1. **Pick by what it does**: changes something on the page -> `<button type="button">`;
   goes somewhere -> `<a href>`; submits a form -> `<button type="submit">`.
2. **Match the look with CSS, not with the tag.** Give the button the same class and reset what
   differs (`font: inherit`, background, border) so it looks like its neighbours.
3. **Do not rebuild a button from a div** (`role="button"`, `tabindex="0"`, key handlers) unless
   a native element truly cannot be used. It is more code and still misses cases.
4. **Say what you found**: if the existing controls are divs, report it and offer to fix them.
   Do not silently copy them, and do not rewrite them unasked.
5. **Check with the keyboard**: Tab reaches it, Enter and Space activate it.

| Thought | Answer |
|---|---|
| "They said: the same way as the other two" | Same look and behavior. Not the same bug. Say so in one line. |
| "A button will look different" | That is what the shared class and a small reset are for. |
| "Consistency with the codebase matters" | Consistency is a reason to fix the others, not to add a third. |

## When not to use

- Non-interactive containers that happen to hold a control.
- Canvas or custom widgets with no native equivalent: follow the ARIA authoring pattern, fully.
