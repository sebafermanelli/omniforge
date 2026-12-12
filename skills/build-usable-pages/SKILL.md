---
name: build-usable-pages
description: Use when adding markup or front-end code to a web page - images, icon buttons, forms, messages that appear, content from a server, animation, viewport settings. A checklist of the defaults that keep a page usable with a screen reader, a keyboard, a password manager, a slow connection and untrusted content.
metadata:
  tier: reference
---

# Build usable pages

Reference checklist. The models we tested followed it unprompted in most runs
([results](evals/scenarios.md)); it is here for other models and for people. Sources are in
[references/sources.md](references/sources.md). The measured skills cover the rest:
`use-native-controls`, `label-form-fields`, `check-text-contrast`, `keep-focus-visible`,
`name-every-dialog`, `show-every-request-state`, `fit-narrow-screens`.

## Content

- **Every informative image has `alt` text** that says what it shows; decorative ones get
  `alt=""`.
- **A button with only an icon has an accessible name** (`aria-label`, or hidden text).
- **Text from a server or a user goes in as text**: `textContent` or text nodes, never
  `innerHTML` built from data.

- **Titles are headings, in order**: one `h1`, sections `h2`, their parts `h3`. No bold text
  standing in for a heading, no skipped level.
- **Link text says where it goes**, and the file type and size for a download: "Price list
  2027 (PDF, 2 MB)", never "click here".
- **Data tables use `th`** for column headers.

- **Money and numbers are formatted by the platform** (`Intl.NumberFormat` with a currency),
  not with `toFixed` and a symbol glued on.

- **Only the newest answer is shown.** In a search-as-you-type box, cancel the previous
  request or ignore an answer that is not for the current text.

## Forms

- **Say what each field is**: `autocomplete` (`name`, `email`, `tel`, `new-password`,
  `current-password`) and the matching `type`. Browsers and password managers fill them in.
- **Inputs are at least 16px** on phones. That stops the zoom on focus; never disable zoom
  with `user-scalable=no` or `maximum-scale=1`.

## Things that appear

- **A message that shows up without taking focus ("Saved") lives in a status region**:
  `role="status"` or `aria-live="polite"`, present in the page before the text is set.
- **A control that shows and hides content says so**: a real `<button>` with `aria-expanded`
  kept in step by the script, or native `<details>` and `<summary>`.
- **Animation honors `prefers-reduced-motion`**, and nothing flashes or loops to get attention.

## Images and loading

- **Give images `width` and `height`** (or CSS `aspect-ratio`) so the page does not jump
  when they arrive.
- **`loading="lazy"` for images below the first screen**, not for the ones visible at once.

## When not to use

- Output that is not a web page: emails, PDFs, terminal interfaces.
- A component library already handles the item: check that it does, then use it.
