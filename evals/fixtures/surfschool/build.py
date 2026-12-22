"""Builds the site into dist/."""
import html
import json
import pathlib
import shutil

ROOT = pathlib.Path(__file__).resolve().parent
DIST = ROOT / "dist"
SITE = json.loads((ROOT / "site.json").read_text(encoding="utf-8"))


def page(body):
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{SITE["name"]}</title>
<link rel="stylesheet" href="/styles.css">
</head>
<body>
<nav><a href="/">Home</a><a href="/guides/">Guides</a><a href="/prices/">Prices</a><a href="/account/">My account</a></nav>
<main>
{body}
</main>
</body>
</html>
"""


def write(path, body):
    target = DIST / path.strip("/") / "index.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(page(body), encoding="utf-8")


def load_guides():
    files = sorted((ROOT / "content" / "guides").glob("*.json"))
    return [json.loads(f.read_text(encoding="utf-8")) for f in files]


def render_guide(guide):
    e = html.escape
    paragraphs = "\n".join(f"<p>{e(p)}</p>" for p in guide["body"])
    questions = "\n".join(f"<h2>{e(x['q'])}</h2>\n<p>{e(x['a'])}</p>" for x in guide["questions"])
    return f"<h1>{e(guide['title'])}</h1>\n<p>{e(guide['summary'])}</p>\n{paragraphs}\n{questions}"


def build():
    shutil.rmtree(DIST, ignore_errors=True)
    shutil.copytree(ROOT / "static", DIST)
    guides = load_guides()
    public = [g for g in guides if not g.get("draft")]
    for guide in guides:
        section = "preview" if guide.get("draft") else "guides"
        write(f"/{section}/{guide['slug']}/", render_guide(guide))
    items = "\n".join(f'<li><a href="/guides/{g["slug"]}/">{html.escape(g["title"])}</a></li>' for g in public)
    write("/", f'<h1>Learn to surf in {SITE["town"]}</h1>\n<p>Small groups, all year round.</p>\n<ul>\n{items}\n</ul>')
    write("/guides/", f"<h1>Guides</h1>\n<ul>\n{items}\n</ul>")
    write("/prices/", '<h1>Prices</h1>\n<ul id="prices"></ul>\n<script src="/prices.js"></script>')
    write("/account/", "<h1>My account</h1>\n<p>Log in to see your bookings.</p>")


if __name__ == "__main__":
    build()
    print("dist/ ready")
