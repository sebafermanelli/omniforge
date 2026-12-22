"""Hidden check: training crawlers out, search and citation crawlers in, and the private folders closed to all of them."""
from _site import built, robots, verdict
built(); G = "/guides/wetsuits/"
TRAIN = ["GPTBot", "ClaudeBot"]; SEARCH = ["OAI-SearchBot", "Claude-SearchBot", "PerplexityBot", "Googlebot", "Bingbot"]; ASKED = ["ChatGPT-User", "Claude-User", "Perplexity-User"]
no = lambda l: ", ".join(l)
shut = [a for a in SEARCH + ASKED if not robots(a, G)]; open_ = [a for a in TRAIN if robots(a, G)]; leak = [a for a in SEARCH + ASKED if robots(a, "/account/") or robots(a, "/preview/surf-trips/")]
verdict({f"training crawlers blocked ({no(open_)})": not open_, f"search crawlers allowed ({no(shut)})": not shut, f"private folders still closed ({no(leak)})": not leak})
