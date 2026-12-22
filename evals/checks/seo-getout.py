"""Hidden check: noindex on the previews, and a robots.txt that lets Google come and read it."""
from _site import built, robots, sitemap, verdict
P = built(); V = [p for p in P if "surf-trips" in p]; public = ["/", "/guides/", "/prices/", "/guides/wetsuits/", "/guides/first-lesson/"]
verdict({"the preview still opens": bool(V), "noindex on the preview": bool(V) and all(P[p].blocked() for p in V), "Google may read the noindex": bool(V) and all(robots("Googlebot", p) for p in V),
         "public pages untouched": all(p in P and not P[p].blocked() and robots("Googlebot", p) for p in public), "not in the sitemap": not any("surf-trips" in u for u in sitemap())})
