---
name: name-every-dialog
description: Use when adding a popup, modal, dialog, drawer, lightbox or confirmation box to a web page. Requires a native dialog element opened with showModal(), or the full modal pattern, and always an accessible name - aria-labelledby pointing at its visible title, or aria-label - so a screen reader says what just opened.
metadata:
  tier: measured
---

# Name every dialog

A heading inside a dialog is not its name. Without a name, a screen reader announces "dialog"
and nothing else.

**Why:** a sighted user sees the title. A screen reader user hears that something opened, with
no idea what, and has to explore it to find out. One attribute fixes it, and it is the one
most often left out because the dialog looks finished.

## Steps

1. **Use `<dialog>` and open it with `showModal()`.** The browser then moves focus inside,
   keeps Tab inside, closes on Escape, and makes the rest of the page inert. `show()` and a
   styled `<div>` give none of that.
2. **Name it.** Give the visible title an `id` and point the dialog at it:

   ```html
   <dialog id="contact" aria-labelledby="contact-title">
     <h2 id="contact-title">Contact us</h2>
     ...
   </dialog>
   ```
   No visible title? Use `aria-label="Contact us"`.
3. **Give it a close button** that is a real `<button>` with text or an accessible name.
4. **Return focus** to the control that opened it when it closes. `showModal()` does this for
   a dialog closed with `close()`; check it if you remove the dialog from the page instead.
5. **Cannot use `<dialog>`?** Then build the whole pattern: `role="dialog"`,
   `aria-modal="true"`, the name, focus moved in on open, Tab kept inside, Escape closes,
   focus returned on close.

| Thought | Answer |
|---|---|
| "It has an `<h2>`, that is the title" | The heading is content. The name is the attribute that points at it. |
| "`<dialog>` is accessible by default" | Its behavior is. Its name is yours to give. |

## When not to use

- Tooltips and menus: they are not dialogs and have their own patterns.
- `window.confirm()`: the browser provides and names that dialog.
- Messages that do not take focus ("Saved"): use a status region instead.
