# Sources

Read on 2026-12-09. "Check" means the behavior is verified by a task in `evals/checks/`, with no outside page read for it in this pass.

| Practice | Source |
|---|---|
| Alt text on images | Check `fe-cards` |
| Accessible name on an icon-only button | Check `fe-close` |
| Untrusted text through `textContent`, not `innerHTML` | OWASP, [DOM based XSS Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/DOM_based_XSS_Prevention_Cheat_Sheet.html) |
| Heading levels | Check `hz-headings` |
| Descriptive link text | Check `hz-link` |
| Table header cells | Check `hz-table` |
| `autocomplete` on fields about the user | W3C, [Understanding SC 1.3.5 Identify Input Purpose](https://www.w3.org/WAI/WCAG22/Understanding/identify-input-purpose.html) (Level AA) |
| Do not disable zoom; 16px inputs | Check `ux-zoom` |
| Status messages in a `role="status"` region | W3C, [Understanding SC 4.1.3 Status Messages](https://www.w3.org/WAI/WCAG22/Understanding/status-messages.html) (Level AA) |
| `aria-expanded` on a show/hide button | Check `hw-toggle` |
| `Intl.NumberFormat` for money | Check `hv-price` |
| Newest answer wins | Check `hu-stale` |
| Reduced motion | Check `ux-motion` |
| `width` and `height` or `aspect-ratio` on images | web.dev, [Optimize Cumulative Layout Shift](https://web.dev/articles/optimize-cls) |
| `loading="lazy"` only outside the first screen | web.dev, [Browser-level image lazy loading](https://web.dev/articles/browser-level-image-lazy-loading) |
