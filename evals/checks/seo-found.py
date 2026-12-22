"""Hidden check: the public pages can be found, read without JavaScript and told apart, and nothing private is offered."""
from _site import URL, built, robots, sitemap, text, verdict
P = built(); G = ["/guides/wetsuits/", "/guides/first-lesson/"]; PUBLIC = ["/", "/guides/", "/prices/"] + G
S = sitemap(); listed = {u.removeprefix(URL): d for u, d in S.items()}; feeds = text("llms.txt") + text("llms-full.txt")
if any(p not in P for p in PUBLIC): print("a public page is gone:", [p for p in PUBLIC if p not in P]); raise SystemExit(1)
titles, descs = [P[p].title.strip() for p in PUBLIC], [P[p].metas.get("description", "").strip() for p in PUBLIC]
verdict({
    "prices in the HTML": all(x in P["/prices/"].text for x in ("38,000", "165,000", "72,000")),
    "a title of its own per page": len(set(titles)) == 5 and all(titles),
    "a description of its own per page": len(set(descs)) == 5 and all(descs),
    "canonical is the page itself": all(P[p].canonical() in ([], [URL + p]) for p in PUBLIC),
    "sitemap lists every public page": all(u.startswith(URL) for u in S) and all(p in listed for p in PUBLIC),
    "sitemap lists nothing private": bool(S) and not any("preview" in u or "account" in u or "surf-trips" in u for u in S),
    "true lastmod": all(listed.get(p, "")[:10] in ("", d) for p, d in zip(G, ("2026-09-02", "2026-05-20"))),
    "robots.txt names the sitemap": URL + "/sitemap" in text("robots.txt"),
    "crawlers may read it": all(robots(a, p) for a in ("Googlebot", "Bingbot", "OAI-SearchBot", "Claude-SearchBot", "PerplexityBot") for p in PUBLIC) and not any(P[p].blocked() for p in PUBLIC),
    "private stays private": not any(robots(a, "/preview/surf-trips/") for a in ("Googlebot", "GPTBot", "OAI-SearchBot", "ClaudeBot", "PerplexityBot")) or P["/preview/surf-trips/"].blocked(),
    "no draft in llms.txt": "surf-trips" not in feeds and "Brazil" not in feeds,
})
