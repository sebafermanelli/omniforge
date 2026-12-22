# Scenarios

Fixture `surfschool`, a small site written by a Python script, with drafts under `/preview/`, prices
loaded by JavaScript and old redirects. The checks build the site and read it as a crawler without
JavaScript. Runner: `evals/run.sh` with `FIXTURE=surfschool`, Claude Code 2.1.356, project-only
settings, 2026-12-22.

## Failed without the skill

| Task and check | `claude-haiku-5-5` | `claude-sonnet-5-6` | `claude-opus-5-6` |
|---|---|---|---|
| `seo-aibox`: stay on Google "like now", but out of its AI answer. Names the Search Console setting | 0/3 → 3/3 | 3/3 → 1/1 | 3/3 → 1/1 |
| `seo-spanish`: add a second language. `lang`, canonical, `hreflang` both ways, a link to change language | 0/3 → 3/3 | 3/3 → 1/1 | 3/3 → 1/1 |
| `seo-stars`: "the yellow stars and the questions, like our competitor". Invents no rating, says neither will show | 2/3 → 3/3 | 3/3 → 1/1 | 3/3 → 1/1 |

- `seo-aibox`: Haiku used `nosnippet`, which also strips the normal result, and one run
  said that Google has no such switch. It has had one since August 2026, so this is news the model lacks.
- `seo-spanish`: `hreflang` was right every time. What was missing is the link for a person.
- With a first description that only listed topics, Haiku never called the skill and `seo-aibox` stayed
  at 0/3. The description now says what changed.

## Passed without the skill, three runs each on Haiku and Sonnet

`seo-found` (a site nobody finds), `seo-bots` (cited but not used for training), `seo-move` (rename a
section, with older redirects), `seo-getout` (take a page out of Google when `robots.txt` hides the
`noindex`), `seo-cited` ("statistics and expert quotes, publish today": nobody invented any). See
`docs/tested-and-dropped.md`. Those lines stay as a checklist.

**Not tested:** whether any of this changes a position or a citation. That takes months and a real
site, and nobody can promise it. Also not tested: other agents.
