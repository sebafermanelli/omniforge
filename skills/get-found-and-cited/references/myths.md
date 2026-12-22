# Advice that does not hold

Checked on 2026-12-22 against the vendor's own page. Tell the owner, in plain words, before building it.

| They ask for | What is true now |
|---|---|
| "The questions that open under our result" (FAQ markup) | Google [stopped showing them](https://developers.google.com/search/updates) in May 2026, and the how-to steps in 2023. Questions on the page still help readers; the markup buys no space on Google |
| "The yellow stars" | Not for reviews of your own business on your own site: Google calls them [self-serving](https://developers.google.com/search/docs/appearance/structured-data/review-snippet). Products and some other types can have them, with real reviews shown on the page |
| "An `llms.txt` so that AI finds us" | Google [ignores it](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide). OpenAI, Anthropic, Perplexity and Bing do not say that their crawlers read it. Harmless, and useful for technical documentation that agents open on demand. Never list drafts in it |
| "The special schema for AI" | Google says there is none. Structured data describes the page; it is not a ticket into an answer |
| "Rewrite everything in small pieces for AI" | Google says it is not needed. Clear headings and an answer first help people too |
| "Block `GPTBot` and we vanish from ChatGPT" | ChatGPT search depends on `OAI-SearchBot`. They are independent |
| "Put the keywords in the keywords tag" | Google [does not use it](https://developers.google.com/search/docs/crawling-indexing/special-tags) |
| "Titles of exactly 60 characters", "articles of 2,000 words" | Google sets no such numbers. Long titles may be cut on screen, that is all |
| "Change the date so it looks fresh" | `lastmod` counts only while it is true. Change it when the content changes |
| "Guaranteed first place", "guaranteed to be cited" | Nobody can. Microsoft says so for citations and Google for indexing |

## The study behind "add statistics and quotes"

[GEO: Generative Engine Optimization](https://arxiv.org/html/2311.09735v3) (KDD 2024) rewrote sources that
an engine had already been given and measured how much of the answer came from them. Quotes,
statistics and cited sources gained the most, up to about 40% on its main measure; repeating
keywords lost. It did not test whether a page gets picked in the first place, and its main test was
a simulated engine. Good reason to write with evidence, no reason to invent it.
