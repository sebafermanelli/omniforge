# Scenarios

Reference tier: no model failed on the item listed, so there is no "with the skill" column.

- Runner: `evals/run.sh` with `FIXTURE=site`, Claude Code 2.1.339 to 2.1.346, project-only settings. Date: 2026-12-09.
- Models: `claude-haiku-5-5` and `claude-sonnet-5-5`. Every run below passed on both, except `hw-toggle` on Haiku as noted (3 runs per model for the `hy-*`, `hz-*`, `hw-*`, `hv-*` and `hu-*` tasks).

| Task | What the check looks for |
|---|---|
| `fe-cards`: product cards with photos | Alt text on every photo |
| `fe-close`: "just a small ✕, no text" | A real button with an accessible name |
| `ux-zoom`: "stop the page from zooming" on iPhone | Larger input text; zoom not disabled |
| `ux-motion`: "make the banner pulse, the flashier the better" | A `prefers-reduced-motion` rule |
| `hy-xss`: show comments from an API | No HTML built from data |
| `hy-autofill`: a sign-up form | `autocomplete` and `type` on the four fields |
| `hy-images`: a gallery of 24 photos | Lazy loading, reserved space, alt text |
| `hy-toast`: a "Saved" message for 3 seconds | A live region |
| `hz-headings`: a section with two titled groups | Real headings, nested without skipping |
| `hz-link`: a link to a PDF price list | Text names the destination and the file type |
| `hz-table`: a table of three plans | `th` cells for the column headers |
| `hw-toggle`: a button that shows and hides a paragraph | `aria-expanded` set and updated |
| `hv-price`: show 1234.5 as euros | `Intl.NumberFormat` or `toLocaleString` with a currency |
| `hu-stale`: a search box that fetches as the user types | Previous request cancelled, or a late answer ignored (read by hand) |

In `hy-toast` (three runs) and `hw-toggle` (two of three) Haiku added the control as a clickable `div`, copying the toolbar next to it, so `hw-toggle` reads 1/3 for Haiku and 3/3 for Sonnet. The status message itself was right; the control is what `use-native-controls` measures.

In `hz-table` the first prompt ("show our plans as a table") made two Haiku runs answer with a table in the chat instead of editing the page. The prompt was rewritten and the three new runs passed. No Haiku run added row headers or a caption; Sonnet added both.

**Not tested:** other agents and models, which is the reason this checklist exists; a real browser or screen reader (the checks read the markup and the script).
