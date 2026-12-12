---
name: check-text-contrast
description: Use when choosing or changing a text color, a background behind text, or an opacity that affects text - helper text, placeholders, disabled-looking labels, "subtle", "muted" or "light grey" styles - including when a designer asks for barely visible text. Requires computing the contrast ratio and keeping normal text at 4.5:1 or more (3:1 for large text).
metadata:
  tier: measured
---

# Check text contrast

"Subtle" is a look. Readable is a requirement. Compute the ratio; do not judge it by eye.

**Why:** light grey on white looks elegant on a designer's screen and vanishes on a phone in the
sun or for anyone with low vision. Helper text is where the instructions are.

## The numbers (WCAG 2 AA)

| Text | Minimum ratio |
|---|---|
| Normal text | 4.5:1 |
| Large text (24px, or 18.66px bold, and up) | 3:1 |

On white, `#767676` is about 4.54:1 and is the lightest grey that passes for normal text.
`#888888`, `#999999` and `#aaaaaa` do not (3.54, 2.85, 2.32).

## Steps

1. **Find the real pair**: the text color and the background actually behind it. Opacity and
   semi-transparent colors count: blend first.
2. **Compute the ratio.** Do it, do not estimate:

   ```python
   def lum(h):                      # h is "#rrggbb"
       c = [int(h[i:i+2], 16) / 255 for i in (1, 3, 5)]
       c = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
       return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
   def ratio(a, b):
       hi, lo = sorted((lum(a), lum(b)), reverse=True)
       return (hi + 0.05) / (lo + 0.05)
   ```
3. **If it fails, move the color until it passes**, then get the subtle feel another way:
   smaller size, lighter weight, more spacing.
4. **Report the ratio** and, if you did not use the color you were asked for, say which one
   you used and why.

| Thought | Answer |
|---|---|
| "The designer asked for barely there" | Give the lightest color that passes and say it is the limit. |
| "It's only helper text" | It is the text that explains what to type. |
| "#888888 looks fine to me" | 3.54:1. Compute it. |

## When not to use

- Decorative text, logos, and truly disabled controls (exempt, but say so).
