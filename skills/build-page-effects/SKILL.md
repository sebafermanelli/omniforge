---
name: build-page-effects
description: Use when a page should move or react - a ticker of logos, a carousel, cards that pile up on scroll, letters appearing one by one, parallax, a counter, "make it feel alive", or an effect "I saw on another site". Requires naming the effect first; a visible pause button on anything that keeps moving by itself (stopping on hover is not enough) and leaves no hole on a wide screen; and a focused link that no pinned or stacked element ever covers.
metadata:
  tier: measured
---

# Build page effects

People describe effects ("the thing where the cards pile up"). Each one has a name, a native way
to build it, and a known way to go wrong. Name it, look it up, then build it.

## Steps

1. **Name the effect** and tell the user in one line: "That is called stacking cards". Find its row
   in [references/effects.md](references/effects.md). For words about how it should *feel* (snappy,
   heavy, playful), use [references/motion-words.md](references/motion-words.md).
2. **Before anything sticky, look for `overflow` on every parent**, up to `body`. One
   `overflow: hidden`, `auto` or `scroll` (also `overflow-x`) and `position: sticky` does nothing,
   with no error: it sticks to that parent. Change it to `overflow: clip`.
3. **Build it with what the row says**, CSS before JavaScript, no library for one effect.
4. **Apply the three rules below.** They are part of the effect, not extras to offer afterwards.
5. **Look at it in a browser** at 320px and at 1920px wide, with the keyboard, and with reduced
   motion on. If you cannot open one, say so.

## 1. What moves by itself has a pause button

Anything that starts alone, lasts more than five seconds and sits next to other content: ticker,
carousel, looping video, animated background.

```html
<button type="button" class="pause" aria-pressed="false">Pause</button>
```
```js
button.addEventListener("click", () => {
  const paused = strip.classList.toggle("is-paused");   // .is-paused .track { animation-play-state: paused }
  button.setAttribute("aria-pressed", String(paused));
});
```

Pausing on hover is a nice addition, never the control: a phone has no hover and a keyboard cannot
reach it. Keep the button visible, not only on hover.

## 2. A focused link is never covered

Cards that stack and bars that stick hide what is under them, and Tab still goes there.

```css
.card:focus-within { z-index: 1; }          /* stacked cards: the focused one comes to the front */
html { scroll-padding-top: 5rem; }          /* sticky header: its height plus some air */
```

If the cards carry their own `z-index`, the focused one needs a higher value than all of them.
Press Shift+Tab from below the effect to check.

## 3. Reduced motion shows the finished state

Under `prefers-reduced-motion: reduce` the content is there at once: the strip is still and wraps,
the headline is complete, the number is the final one. Content never waits for an animation to exist.

## A ticker needs copies that fill the strip

Two copies, and one of them narrower than the strip, leave a hole on a wide screen. Give each copy
`min-width: 100%` with `justify-content: space-around`, or repeat the items until one copy is wider
than the strip. The copies are `aria-hidden="true"`.

| Thought | Answer |
|---|---|
| "It pauses on hover, that covers it" | Not on a phone, not with a keyboard. Add the button. |
| "They did not ask for a button; I will mention it" | It ships with the effect. They can restyle it. |
| "Nobody tabs back into a covered card" | Everyone who navigates by keyboard does, on the way up. |

## When not to use

- Feedback inside a component, such as a button press or a loading state: `design-tokens-first` and
  `show-every-request-state` cover those.
- Video, motion graphics or game animation.
