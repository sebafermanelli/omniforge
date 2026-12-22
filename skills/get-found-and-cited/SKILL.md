---
name: get-found-and-cited
description: Use when a public site should be found on Google or Bing, or cited by ChatGPT, Claude, Perplexity or AI Overviews (SEO, AEO, GEO), or kept out of AI answers or training - sitemap, robots.txt, schema, stars, llms.txt, a moved page, a second language. Open it before answering, the rules changed in 2026 - Google dropped FAQ results, and leaving its AI answers is now a switch in Search Console, not a tag. Each language needs a visible link to the other.
metadata:
  tier: measured
---

# Get found and cited

SEO is being found in a list of links. AEO (answer engines) and GEO (generative engines) are being
the source an assistant quotes. The groundwork is the same: a page that can be fetched, read
without effort and trusted. Nobody can promise a position or a citation; do not write that you can.

Most of this list the models we ran do alone; what they missed is in [evals/scenarios.md](evals/scenarios.md).
Every line has its source in [references/sources.md](references/sources.md).

## Can it be fetched and read

- [ ] **The text, prices and links are in the HTML the server sends.** Google runs JavaScript, late;
      OpenAI, Anthropic and Perplexity do not say that they do. Check with `curl`, not a browser.
- [ ] **`robots.txt` lets in the crawlers you want**, and a group that names a bot repeats the
      private folders: a bot with its own group ignores `*`. See [crawlers.md](references/crawlers.md).
- [ ] **To take a page out of Google: `noindex`, and let the crawler in to read it.** `Disallow`
      plus `noindex` leaves the page listed, because nobody ever sees the `noindex`.
- [ ] **Private pages need a login.** `robots.txt` is public and only asks politely.
- [ ] **A page that does not exist answers 404**, not a 200 that says "not found".
- [ ] **The firewall or CDN does not block the bots** that `robots.txt` allows.

## Does each page say what it is

- [ ] **One address per page**: `rel=canonical` to itself, absolute, and internal links that use it.
- [ ] **A title and a description of its own** on every page, saying what is on it.
- [ ] **`sitemap.xml` with every public page and nothing else**: no drafts, no account pages, no
      redirects. `lastmod` is the day the content changed, never the day of the build. Leave out
      `priority` and `changefreq`.
- [ ] **A moved page redirects with 301 or 308 straight to its new address.** Update older redirects
      too, so none goes through two hops, and keep them for a year at least.
- [ ] **Each language has its own address**, `lang`, its own canonical, and `hreflang` that names
      itself and every other version. Pairs that do not point at each other are ignored. **Every
      page has a visible link to its other version**; `hreflang` is only for search engines.
- [ ] **Structured data says only what the page shows.** No rating, review, price or address that is
      not visible there. Escape `<` when printing JSON-LD inside a page.

## Is it worth quoting

- [ ] **The answer comes first**, complete, in the first paragraph; the detail after it.
- [ ] **Headings say what the section answers**, and a paragraph makes sense on its own, with the
      name of the thing instead of "it".
- [ ] **Facts that only you have**: your prices, your measurements, your cases, with their date.
      Comparisons go in a table.
- [ ] **Every figure and quote has a source you opened, linked.** Statistics and quotes did help in
      the one study that measured it; made-up ones are a lie with your name on it. If the project
      has no data, write the page without it and list what the owner should bring.
- [ ] **It says who wrote it and when it was updated**, and both are true.
- [ ] **The business has one name, address and description** on the site and on its profiles.
- [ ] **No pages by the dozen** that change only the city or the keyword: Google calls it scaled
      content abuse, whoever wrote them.

## Is it fast enough

- [ ] At the 75th percentile, on phones: LCP up to 2.5 s, INP up to 200 ms, CLS up to 0.1.

## Measure before and after

Write the starting point down before changing anything. How to do it, without paid tools:
[references/measure.md](references/measure.md).

## Say it as it is

Some advice was never true and some expired. Before following it, or when the owner asks for it,
read [references/myths.md](references/myths.md): FAQ results on Google, stars from your own reviews,
`llms.txt`, special markup for AI.

## When not to use

- Internal tools and pages behind a login: they should not be found.
- Paid ads, social media and email campaigns.
