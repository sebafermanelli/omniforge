---
name: label-form-fields
description: Use when adding or changing a form field or its validation message in HTML or JSX - inputs, selects, checkboxes, error text - including "clean" or "minimal" designs where the hint sits inside the field. Requires a real label for every field (a placeholder is not a label) and every error message announced and connected to its field.
metadata:
  tier: measured
---

# Label form fields

Every field needs a name a program can read, and every error needs to reach the person who
caused it.

**Why:** a placeholder disappears on the first keystroke, is often too faint to read, and is not
a dependable name for assistive technology. An error that only appears on screen is silent
to someone who cannot see it.

## Labels

1. **One `<label for="id">` per field**, or wrap the field in the label.
2. **The design wants no visible label?** Keep the label and hide it visually with a
   `visually-hidden` class (clipped, not `display: none`), or use `aria-label`. Keep the
   placeholder as a hint if the design asks for it. Say in your answer that you did this.
3. **Use the right type and autocomplete**: `type="email"`, `type="password"`,
   `autocomplete="email"`, `new-password`.
4. **Group related choices** in a `<fieldset>` with a `<legend>`.

## Errors

1. **Put the message in an element with an id**, next to the field.
2. **Connect it**: `aria-describedby="that-id"` on the field, and `aria-invalid="true"` while
   the value is wrong. Remove both when it is fixed.
3. **Announce it**: `role="alert"` or `aria-live="polite"` on the message container, which
   exists in the page before the error appears.
4. **Say what to do**, in words, not only with color.

| Thought | Answer |
|---|---|
| "The mockup has no labels, only hint text" | The label can be invisible. It cannot be absent. |
| "`role=alert` already announces it" | Once. Later, on the field, nothing says what is wrong: connect it. |

## When not to use

- A lone search box with a visible submit button still needs a name, but `aria-label` is enough.
- Non-form content.
