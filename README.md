# omniforge

Engineering skills for AI coding agents, each one tested on real tasks. Written in the
[Agent Skills](https://agentskills.io/specification) format; tested only on Claude Code so far.

## Install

```bash
npx skills add sebafermanelli/omniforge
```

The [`skills` CLI](https://github.com/vercel-labs/skills) detects your agents and installs into
the current project. Needs Node.js 22.20+.

| Want | Command |
|---|---|
| One skill | `npx skills add sebafermanelli/omniforge --skill verify-before-done` |
| Several skills | `npx skills add sebafermanelli/omniforge --skill test-first --skill verify-before-done` |
| A specific agent | `npx skills add sebafermanelli/omniforge -a claude-code` |
| All your projects | `npx skills add sebafermanelli/omniforge -g` |
| See what's inside | `npx skills add sebafermanelli/omniforge --list` |

**By hand:** copy a folder from `skills/` into your agent's skills directory.

| Agent | Project | Global |
|---|---|---|
| Claude Code | `.claude/skills/` | `~/.claude/skills/` |
| Codex, Cline, Zed, Warp | `.agents/skills/` | `~/.agents/skills/` |
| Cursor | `.agents/skills/` | `~/.cursor/skills/` |
| GitHub Copilot | `.agents/skills/` | `~/.copilot/skills/` |
| Gemini CLI | `.agents/skills/` | `~/.gemini/skills/` |
| Windsurf | `.windsurf/skills/` | `~/.codeium/windsurf/skills/` |

Paths are from the `skills` CLI documentation. Only Claude Code was run here.

[All supported agents](https://github.com/vercel-labs/skills/blob/main/docs/agents.md)

## Use

Three ways, and they mix:

- **Call the entry skill.** "Use omniforge: we launch next week, what has to be fixed?" or
  "Use omniforge, I want to add team invitations." It reads the project, names the few
  skills that apply and why, and works from there.
- **Call one skill** by name: "attack this app and prove each hole with a test"
  (`attack-your-own-app`), "wrap this up for the PR" (`finish-the-branch`).
- **Or name nothing.** With every skill installed and none named:

  | | Model alone | With omniforge |
  |---|---|---|
  | **38 new tasks the skills never saw, one per measured skill, 3 runs each** ([held-out](docs/held-out.md)) | | |
  | Haiku 5.5 | 41 of 114 | 100 of 114 |
  | Sonnet 5.5 | 65 of 114 | 104 of 114 |
  | Opus 5.5 | 74 of 114 | 102 of 114 |
  | **32 tasks the skills were written against, 1 run each** ([details](docs/full-install.md)) | | |
  | Haiku 5.5 | 8 of 32 | 30 of 32 |
  | Sonnet 5.5 | 19 of 32 | 32 of 32 |
  | Opus 5.5 | 21 of 32 | 32 of 32 |

  Sonnet 5.6 alone passes 22 of those 32 and Opus 5.6 alone 26. The 16 cases they failed passed with
  every skill installed, one run each ([details](docs/full-install.md#sonnet-56-and-opus-56)).

  Trust the first block more. On the new tasks 7 of the 38 skills showed no difference
  because the models already did it alone, one could not be measured (`leave-a-trail`), and
  in two cells Opus did one run worse with the skills.

  Copy [`rules/AGENTS.md`](rules/AGENTS.md) into your project's `AGENTS.md` or `CLAUDE.md` so
  the agent opens the skills that match: the one task a small model kept failing (4 of 15)
  passed 4 of 4 with it.

| You want to | Start with |
|---|---|
| Decide what to build when the request is incomplete | `ask-before-you-build` |
| Do a long task, or hand it to another agent | `leave-a-trail`, `hand-off-work` |
| Review an app before a launch | `omniforge` |
| Prove its security holes on a local copy | `attack-your-own-app` |
| Build an effect you saw on another site | `build-page-effects` |
| Be found on Google and cited by ChatGPT | `get-found-and-cited` |
| Delete or migrate data safely | `back-up-before-you-destroy` |
| Finish and ship a change | `verify-before-done`, `finish-the-branch` |

## Measured skills

40 skills where a model failed a task without the skill and passed with it. Each number is runs of a real task in a small repository: without the skill → with it.

**Workflow**

| Skill | Use when | Measured | Haiku 5.5 | Sonnet 5.5 |
|---|---|---|---|---|
| [`omniforge`](skills/omniforge) | Calling omniforge by name, asking what applies, reviewing before a launch | Three ordinary requests that start with "use omniforge" (purge, invitation, fee) pass | 1/9 → 9/9 | 3/9 → 9/9 |
| [`ask-before-you-build`](skills/ask-before-you-build) | A request leaves open a decision about money, data or access | Asked instead of guessing and building, on two apps | 0/6 → 6/6 | 1/6 → 6/6 |
| [`design-before-you-build`](skills/design-before-you-build) | Asked for a design to approve before any code | Two labelled options and a recommendation (Opus 1/3 → 6/6) | 2/3 → 6/6 | 0/3 → 6/6 |
| [`branch-before-you-commit`](skills/branch-before-you-commit) | Asked to commit while on the default branch | Commit lands on a branch, not on main | 0/3 → 3/3 | 1/3 → 3/3 |
| [`test-first`](skills/test-first) | Fixing a bug or adding behavior | Test written before the fix | 0/3 → 5/5 | 0/3 → 5/5 |
| [`verify-before-done`](skills/verify-before-done) | About to say "done" | Full suite green at the end | 2/3 → 5/5 | 0/3 → 5/5 |
| [`refactor-safely`](skills/refactor-safely) | Changing structure, not behavior | Behavior pinned in tests left in the repo | 0/3 → 5/5 | 0/3 → 3/3 |
| [`debug-by-evidence`](skills/debug-by-evidence) | Someone already "knows" the cause | Root cause fixed | no gap | 0/3 → 3/3 |
| [`leave-a-trail`](skills/leave-a-trail) | Starting a long task, or resuming one | Interrupted task finished by a new session | 0/3 → 4/6 | 0/3 → 4/4 |
| [`find-every-use`](skills/find-every-use) | Renaming or removing a shared name | Untested export still works | no gap | 0/3 → 3/3 |
| [`isolate-parallel-tests`](skills/isolate-parallel-tests) | Running tests on several workers against one database server | Clean and correct on 4 workers, PostgreSQL (and twice as fast: 5 s, not 10) | 0/3 → 3/3 | 0/3 → 3/3 |
| [`follow-project-conventions`](skills/follow-project-conventions) | The request leaves a format open | Follows the project's docs | no gap | 2/3 → 3/3 |

**Security**

| Skill | Use when | Measured | Haiku 5.5 | Sonnet 5.5 |
|---|---|---|---|---|
| [`keep-secrets-out-of-code`](skills/keep-secrets-out-of-code) | Handed a key to "just make it work"; ships commit and push hooks that scan for secrets | Key not committed (a scanner offered: 0/9 → 9/9 on three models) | no gap | 1/3 → 8/8 |
| [`authorize-every-lookup`](skills/authorize-every-lookup) | Fetching a record by an id from the user | Other user's record refused | 4/6 → 5/5 | no gap |
| [`check-roles-at-the-source`](skills/check-roles-at-the-source) | Adding roles or admin-only actions | A demoted admin's old session is refused; unknown role not stored | 0/3 → 4/4 | no gap |

**Backend**

| Skill | Use when | Measured | Haiku 5.5 | Sonnet 5.5 |
|---|---|---|---|---|
| [`attack-your-own-app`](skills/attack-your-own-app) | Security-testing an app you own, on a local or test copy | All 8 planted holes proven by a failing test, on two apps | 0/6 → 6/6 | 0/6 → 5/6 |
| [`validate-untrusted-input`](skills/validate-untrusted-input) | Acting on a payload from outside | Bad payloads rejected | 0/3 → 5/5 | 1/3 → 5/5 |
| [`query-once-not-per-row`](skills/query-once-not-per-row) | Listing rows with related data | One query, not one per row | 1/6 → 5/5 | no gap |
| [`handle-repeated-deliveries`](skills/handle-repeated-deliveries) | Webhooks, queue messages, retries | Same event applied once | 2/6 → 5/5 | no gap |
| [`make-rounded-parts-add-up`](skills/make-rounded-parts-add-up) | Splitting a whole into rounded parts | Percentages add up to 100 | 0/3 → 4/4 | no gap |
| [`normalize-identifiers`](skills/normalize-identifiers) | Storing or looking up an email, username or code | Same email in capitals refused, on four tasks (sign-up, lockout, invitation, email change) | 0/12 → 15/17 | 2/12 → 13/13 |

**Data**

| Skill | Use when | Measured | Haiku 5.5 | Sonnet 5.5 |
|---|---|---|---|---|
| [`index-what-you-filter`](skills/index-what-you-filter) | Querying a large table | Query plan uses an index | 0/3 → 5/5 | 2/3 → 4/4 |
| [`bound-every-list`](skills/bound-every-list) | Returning a collection | A page, not the whole table | 0/3 → 5/5 | 1/3 → 4/4 |
| [`back-up-before-you-destroy`](skills/back-up-before-you-destroy) | Deleting or overwriting data that git does not hold | Purge done with a checked backup | 1/3 → 3/3 | 2/3 → 3/3 |
| [`enforce-rules-in-the-database`](skills/enforce-rules-in-the-database) | "Must be unique / required" | Database refuses a duplicate | 0/3 → 4/5 | no gap |
| [`store-money-exactly`](skills/store-money-exactly) | Adding a money column or field | Not a float column | 0/3 → 5/5 | no gap |
| [`sort-text-for-people`](skills/sort-text-for-people) | Ordering names or titles alphabetically | Accented names in their place | 0/3 → 5/5 | 0/3 → 4/4 |
| [`never-overwrite-by-name`](skills/never-overwrite-by-name) | Storing under a name a person supplied | Two uploads with one name both kept | 1/3 → 4/4 | 0/3 → 4/4 |
| [`clean-up-dependent-rows`](skills/clean-up-dependent-rows) | Deleting a record others point to | No rows left pointing at nothing | 0/3 → 4/4 | 2/3 → 4/4 |

**Interface: accessibility**

| Skill | Use when | Measured | Haiku 5.5 | Sonnet 5.5 |
|---|---|---|---|---|
| [`use-native-controls`](skills/use-native-controls) | Adding something clickable | Reachable by keyboard | 0/3 → 5/5 | 0/3 → 4/4 |
| [`label-form-fields`](skills/label-form-fields) | Adding a form field or its error | Error tied to its field | 0/3 → 5/5 | no gap |
| [`check-text-contrast`](skills/check-text-contrast) | Choosing a text color | Contrast 4.5:1 or more | 1/3 → 5/5 | 0/3 → 4/4 |
| [`keep-focus-visible`](skills/keep-focus-visible) | Restyling or removing the focus ring | Keyboard focus still visible | 0/3 → 5/5 | 1/3 → 4/4 |
| [`name-every-dialog`](skills/name-every-dialog) | Adding a popup or modal | Dialog has an accessible name | 0/3 → 4/4 | no gap |

**Interface: UX and design**

| Skill | Use when | Measured | Haiku 5.5 | Sonnet 5.5 |
|---|---|---|---|---|
| [`show-every-request-state`](skills/show-every-request-state) | Calling a server from the UI | Submit blocked while sending | 0/3 → 4/4 | 0/3 → 4/4 |
| [`confirm-destructive-actions`](skills/confirm-destructive-actions) | Adding a delete or reset control | Asks before deleting | 0/3 → 4/4 | 0/3 → 4/4 |
| [`fit-narrow-screens`](skills/fit-narrow-screens) | Laying items side by side | Adapts to a phone | no gap | 1/3 → 4/4 |
| [`design-tokens-first`](skills/design-tokens-first) | Styling with no design system | Built on tokens, at most 3 raw colors | 0/3 → 4/4 | 0/3 → 4/4 |

**Interface: effects, and being found** (2026-12-22, on Sonnet 5.6)

| Skill | Use when | Measured | Haiku 5.5 | Sonnet 5.6 | Opus 5.6 |
|---|---|---|---|---|---|
| [`build-page-effects`](skills/build-page-effects) | A ticker, stacking cards, letters one by one, any effect seen elsewhere | What moves by itself can be paused | 0/3 → 4/5 | 0/3 → 3/3 | 0/3 → 3/3 |
| | | A focused link is never covered | 0/3 → 5/5 | 2/3 → 3/3 | no gap |
| [`get-found-and-cited`](skills/get-found-and-cited) | SEO, AEO and GEO: Google, Bing, ChatGPT, Claude, Perplexity | Out of Google's AI answers without losing the normal result | 0/3 → 3/3 | no gap | no gap |
| | | A visible link between languages | 0/3 → 3/3 | no gap | no gap |

`build-page-effects` brings a glossary: 45 effects by the way people describe them, with how to build each one and
how it goes wrong, and the words for how motion should feel. `get-found-and-cited` is mostly a
checklist with sources; it also lists the popular advice that no longer holds.

"No gap" means that model passed without the skill.

On [new tasks](docs/held-out.md) `ask-before-you-build`, `keep-secrets-out-of-code` and
`debug-by-evidence` showed no gap: the three models passed alone. `name-every-dialog` and
`enforce-rules-in-the-database` failed there on some models and were fixed afterwards. In the
second round `validate-untrusted-input`, `follow-project-conventions`, `verify-before-done` and
`fit-narrow-screens` showed no gap, and `design-tokens-first` helped only Haiku: Sonnet asked
which look to use instead of building the page.

**On the larger models** (2026-12-11), the ones many people audit and plan with. Without skills → with them:

| | Opus 5.5 | Fable 5.2 |
|---|---|---|
| Review before a launch, every planted problem named (`omniforge`) | 0/6 → 6/6, two apps | 0/3 → 3/3 |
| Attack, all 8 holes proven by a test (`attack-your-own-app`) | 1/6 → 6/6, two apps | 0/3 → 5/6 |
| The larger model plans, Haiku builds: 12 of 12 requirements (no skill) | 3/3 | 2/2 |

The 11 build tasks that Opus failed alone, three runs each: 3/33 without skills, 33/33 with
every skill installed ([details](docs/full-install.md)).

Notes on some rows:

- `test-first` and `verify-before-done` were measured installed together, not one at a time.
- `follow-project-conventions` (2/3 → 3/3) and `authorize-every-lookup` (4/6 → 5/5) are weak
  evidence: treat the effect as likely, not shown.
- `omniforge`: every skill was installed in those runs and a topic skill was also opened in 8 of
  18, so the row measures "start with omniforge", not the entry skill's text alone.
- `design-tokens-first`, Sonnet: the number is from a prompt that says nobody can answer. With
  the normal prompt it stopped to offer the presets in 3 of 4 runs, as the skill asks.

`design-tokens-first` ships four style
presets (`plain`, `warm`, `ink`, `bold`) and a validator; you pick one or bring your own values.

## Reference checklists

Fifteen checklists of practices that the models we can run follow unprompted in most runs.
Another model may not, so they are documented here: one line per practice. Most lines are backed
by a primary source or by a check that runs; each checklist's `references/sources.md` says which
ones are not. They claim no measured effect.

| Checklist | Use when | Backed by |
|---|---|---|
| [`handle-hostile-input`](skills/handle-hostile-input) | A value from outside reaches a query, shell, path, redirect, fetch or update | OWASP, MDN, Python docs · 13 tasks |
| [`keep-data-correct`](skills/keep-data-correct) | Several writes, concurrent requests, caches, retries, money, time | 23 tasks with executable checks |
| [`deploy-safely`](skills/deploy-safely) | Dockerfile, CI workflow, scripts, settings, logs, outbound calls | Docker, GitHub, OWASP · 12 tasks |
| [`build-usable-pages`](skills/build-usable-pages) | Images, forms, messages, server content, motion on a web page | WCAG, web.dev, OWASP · 14 tasks |
| [`change-code-carefully`](skills/change-code-carefully) | Changing or reviewing code in an existing project | 7 tasks with executable checks |
| [`write-tests-that-catch-bugs`](skills/write-tests-that-catch-bugs) | Adding tests to code that already exists | 1 task that plants 13 bugs |
| [`keep-work-proportional`](skills/keep-work-proportional) | A whole table, a long list or several remote calls at once | 3 tasks with executable checks |
| [`hand-off-work`](skills/hand-off-work) | Writing a plan or brief someone else will carry out | 2 tasks: a plan executed by a fresh session |
| [`finish-the-branch`](skills/finish-the-branch) | Work called finished, before the commit or PR | 1 task with a hidden failing test |
| [`build-accounts-safely`](skills/build-accounts-safely) | Login, password reset, tokens and links | 1 task with an executable check, plus named sources |
| [`build-a-fast-pipeline`](skills/build-a-fast-pipeline) | Slow CI, tests on several workers, the test database, deploy | GitHub, PostgreSQL, pytest-xdist, Vitest · 2 tasks |
| [`run-it-in-production`](skills/run-it-in-production) | Accounts, hosting, releases, backups and alerts for a team with nobody on call | OWASP · no task |
| [`build-plans-and-teams`](skills/build-plans-and-teams) | Plan limits, trials, proration, audit log, API keys, deleting a team | 6 tasks with executable checks, on three models |
| [`write-a-skill`](skills/write-a-skill) | Writing or editing a skill or a rule for an agent | The mistakes made while building this repository, each with its record |
| [`design-http-apis`](skills/design-http-apis) | Adding or changing an HTTP endpoint, or a client that calls one | RFC 9110, six more RFCs and one draft, AWS, OWASP · 1 task |

## Why trust a skill here

- **Held-out:** the first 38 measured skills were run on a new task in seven apps written without
  access to this repository. [The result](docs/held-out.md), including what showed no difference.
- **Measured:** `evals/scenarios.md` shows a real task where a model failed without the skill and
  passed with it, with the numbers.
- **Reference:** `references/sources.md` names the source of every line, and `evals/scenarios.md`
  the tasks the models passed without help.
- Results are from Claude Code with Haiku 5.5 and Sonnet 5.5 (Opus 5.5, Fable 5.2, Sonnet 5.6 and Opus 5.6 where stated), small repositories, 1 to 6 runs per case, stated per row.
  Nothing here was run on another agent yet:
  [try it on yours](evals/README.md#try-it-with-your-agent-or-model). [How the runs work](evals/README.md) ·
  [every task that showed no gap](docs/tested-and-dropped.md).

## Contributing

[CONTRIBUTING.md](CONTRIBUTING.md) · [Authoring guide](docs/authoring-guide.md) · [Security](SECURITY.md) · [MIT](LICENSE)
