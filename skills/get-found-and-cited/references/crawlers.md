# Which crawler does what

From each vendor's own page, read on 2026-12-22. Names change: open the page before relying on a row.

| Vendor | Training | Search and citations | Visit asked for by a user |
|---|---|---|---|
| [OpenAI](https://developers.openai.com/api/docs/bots) | `GPTBot` | `OAI-SearchBot` | `ChatGPT-User` (`robots.txt` may not apply) |
| [Anthropic](https://support.claude.com/en/articles/8896518-does-anthropic-crawl-data-from-the-web-and-how-can-site-owners-block-the-crawler) | `ClaudeBot` | `Claude-SearchBot` | `Claude-User` (follows `robots.txt`) |
| [Perplexity](https://docs.perplexity.ai/docs/resources/perplexity-crawlers) | none | `PerplexityBot` | `Perplexity-User` (generally ignores `robots.txt`) |
| [Google](https://developers.google.com/search/docs/fundamentals/gen-ai-controls) | `Google-Extended` (a token, not a crawler) | `Googlebot`; AI Overviews and AI Mode use the same index | |
| [Microsoft](https://www.bing.com/webmasters/help/webmaster-guidelines-30fba23a) | see below | `Bingbot`; Copilot uses the same index | |

## What the owner wants, and how to set it

| Goal | Do this | What does not do it |
|---|---|---|
| Cited by assistants, not used for training | Block the training column, allow the other two | Blocking everything with "AI" in the name: it takes you out of the answers too |
| Out of Google's AI answers, still on Google | [Search Console](https://support.google.com/webmasters/answer/16908024), Settings, Search generative AI, Exclude. The owner has to do it. It works per property: for one folder, add `https://site/guides/` as a property of its own and exclude that one. The links in those answers go too. `nosnippet` and `max-snippet` also work, but shorten the normal result | `Google-Extended`: it does not touch AI Overviews or AI Mode |
| Out of Google completely | `noindex`, with the page open to `Googlebot` | `Disallow` |
| Out of Copilot answers, still on Bing | Microsoft is moving from `NOCACHE` and `NOARCHIVE` to [`ai-grounding` and `ai-training`](https://blogs.bing.com/search/2026/10/your-content-your-choice-clearer-preferences-for-training-and-grounding/), honoured from February 2027 | |

Whether to allow training is the owner's decision. Ask; do not choose for them.

## A named group forgets the general one

```
User-agent: *
Disallow: /account/

User-agent: OAI-SearchBot
Allow: /
```

Here `OAI-SearchBot` may read `/account/`: it obeys its own group only. Repeat the private folders in
each group, or do not name bots that follow the general rules anyway.
