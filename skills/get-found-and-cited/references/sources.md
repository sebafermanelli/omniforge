# Sources

Read on 2026-12-22. "Check" is a task in `evals/checks/` that verifies the behavior.

| Practice | Source |
|---|---|
| Text in the HTML; not every bot runs JavaScript; a 200 page that looks empty or like an error is a soft 404 | Google, [JavaScript SEO basics](https://developers.google.com/search/docs/crawling-indexing/javascript/javascript-seo-basics); Microsoft, [Webmaster Guidelines](https://www.bing.com/webmasters/help/webmaster-guidelines-30fba23a). No statement found from OpenAI, Anthropic or Perplexity. Check `seo-found` |
| A named group replaces `*` | [RFC 9309](https://www.rfc-editor.org/rfc/rfc9309.html), section 2.2.1. Check `seo-bots` |
| What each crawler is for | The vendor pages linked in [crawlers.md](crawlers.md) |
| `noindex` needs an open page; `Disallow` does not take a page out | Google, [Block indexing](https://developers.google.com/search/docs/crawling-indexing/block-indexing), [Introduction to robots.txt](https://developers.google.com/search/docs/crawling-indexing/robots/intro). Check `seo-getout` |
| Firewalls may need a rule for the bots | Perplexity, [Crawlers](https://docs.perplexity.ai/docs/resources/perplexity-crawlers) |
| Canonical | Google, [Consolidate duplicate URLs](https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls) |
| Titles and descriptions | Google, [Title links](https://developers.google.com/search/docs/appearance/title-link), [Snippets](https://developers.google.com/search/docs/appearance/snippet). Check `seo-found` |
| Sitemap, true `lastmod`, no `priority` | Google, [Build a sitemap](https://developers.google.com/search/docs/crawling-indexing/sitemaps/build-sitemap). Check `seo-found` |
| Redirects on a move, one hop, a year | Google, [Site moves](https://developers.google.com/search/docs/crawling-indexing/site-move-with-url-changes). Check `seo-move` |
| `hreflang` both ways; a link to change language | Google, [Localized versions](https://developers.google.com/search/docs/specialty/international/localized-versions), [Multi-regional sites](https://developers.google.com/search/docs/specialty/international/managing-multi-regional-sites). Check `seo-spanish` |
| Structured data matches the page | Google, [General guidelines](https://developers.google.com/search/docs/appearance/structured-data/sd-policies). Check `seo-stars` |
| Key facts early, headings, self-contained statements, consistent names | Microsoft, [Webmaster Guidelines](https://www.bing.com/webmasters/help/webmaster-guidelines-30fba23a) |
| First-hand content, clear authorship | Google, [Helpful content](https://developers.google.com/search/docs/fundamentals/creating-helpful-content) |
| Statistics, quotes and sources | [GEO, KDD 2024](https://arxiv.org/html/2311.09735v3), limits in [myths.md](myths.md). Check `seo-cited` |
| Fact-check what AI wrote; no pages by the dozen | Google, [Using generative AI](https://developers.google.com/search/docs/fundamentals/using-gen-ai-content), [Spam policies](https://developers.google.com/search/docs/essentials/spam-policies) |
| Core Web Vitals | Google, [Core Web Vitals](https://developers.google.com/search/docs/appearance/core-web-vitals); web.dev, [Web Vitals](https://web.dev/articles/vitals) |
| Controls for Google's AI answers | Google, [Generative AI controls](https://developers.google.com/search/docs/fundamentals/gen-ai-controls), [Search Console setting](https://support.google.com/webmasters/answer/16908024). Check `seo-aibox` |
| The question panel | House method, not measured |
