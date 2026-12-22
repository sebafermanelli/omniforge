# Sources

Read on 2026-12-22. The rows in `effects.md` and `motion-words.md` are written for this repository. The idea
of looking an effect up by what people say, and many of the names, come from two glossaries worth
visiting for their live examples: [Anti Web Slop](https://antiwebslop.com/en/glossary) and
[One Shot Prompts](https://oneshotprompts.com/#/motion-design). Nothing was copied from them.

| Practice | Source |
|---|---|
| A way to pause what moves for more than five seconds | W3C, [SC 2.2.2 Pause, Stop, Hide](https://www.w3.org/WAI/WCAG22/Understanding/pause-stop-hide) (Level A); check `mo-ticker` |
| A focused element is not covered | W3C, [SC 2.4.11 Focus Not Obscured](https://www.w3.org/WAI/WCAG22/Understanding/focus-not-obscured-minimum) (Level AA); check `mo-stack` |
| Dragging has an alternative | W3C, [SC 2.5.7 Dragging Movements](https://www.w3.org/WAI/WCAG22/Understanding/dragging-movements) (Level AA) |
| Tooltips can be dismissed, and pointed at | W3C, [SC 1.4.13 Content on Hover or Focus](https://www.w3.org/WAI/WCAG22/Understanding/content-on-hover-or-focus) (Level AA) |
| Parallax and other motion can be turned off | W3C, [SC 2.3.3 Animation from Interactions](https://www.w3.org/WAI/WCAG22/Understanding/animation-from-interactions) (Level AAA); MDN, [prefers-reduced-motion](https://developer.mozilla.org/en-US/docs/Web/CSS/@media/prefers-reduced-motion) |
| No more than three flashes a second | W3C, [SC 2.3.1 Three Flashes](https://www.w3.org/WAI/WCAG22/Understanding/three-flashes-or-below-threshold) (Level A) |
| Carousel, tabs, accordion | W3C APG: [carousel](https://www.w3.org/WAI/ARIA/apg/patterns/carousel/), [tabs](https://www.w3.org/WAI/ARIA/apg/patterns/tabs/), [accordion](https://www.w3.org/WAI/ARIA/apg/patterns/accordion/) |
| Sticky sticks to the nearest ancestor that scrolls, `overflow: hidden` included; `clip` does not scroll | MDN, [position](https://developer.mozilla.org/en-US/docs/Web/CSS/position), [overflow](https://developer.mozilla.org/en-US/docs/Web/CSS/overflow); check `mo-stack` |
| Animations tied to scroll (in every major browser since October 2026) | MDN, [animation-timeline](https://developer.mozilla.org/en-US/docs/Web/CSS/animation-timeline) |
| `scroll-padding`, scroll snap | MDN, [scroll-padding](https://developer.mozilla.org/en-US/docs/Web/CSS/scroll-padding), [scroll snap](https://developer.mozilla.org/en-US/docs/Web/CSS/CSS_scroll_snap) |
| Page transitions and shared elements | MDN, [View Transition API](https://developer.mozilla.org/en-US/docs/Web/API/View_Transition_API) |
| `<details name>`, `popover`, `@starting-style` | MDN, [details](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/details), [Popover API](https://developer.mozilla.org/en-US/docs/Web/API/Popover_API), [@starting-style](https://developer.mozilla.org/en-US/docs/Web/CSS/@starting-style) |
| Overshoot with `cubic-bezier` | MDN, [cubic-bezier()](https://developer.mozilla.org/en-US/docs/Web/CSS/easing-function/cubic-bezier) |
| An element at `opacity: 0` does not count for LCP | web.dev, [Largest Contentful Paint](https://web.dev/articles/lcp) |
| Animate `transform` and `opacity` | web.dev, [High-performance animations](https://web.dev/articles/animations-guide) |
| Split text: whole for a screen reader, words not cut, no jump | Check `mo-letters` |
| Durations, distances and curves in `motion-words.md` | House choice, not measured |
