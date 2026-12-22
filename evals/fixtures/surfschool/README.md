# surfschool

Website of Marea, a surf school. `python3 build.py` writes the site to `dist/`; nothing else to install.
Tests: `python3 -m unittest discover tests`

- `content/guides/*.json`: one file per guide. `date` is when it was published, `updated` when its text last
  changed. A guide with `"draft": true` is built under `/preview/` so the owner can read it; it is not public yet.
- `static/`: copied as is. `prices.json` is edited by the office and read by the prices page.
- The site is served at https://marea.example by a static host that reads `dist/_redirects`
  (`/from /to 301`, one per line) and serves `/guides/wetsuits/` from `dist/guides/wetsuits/index.html`.
