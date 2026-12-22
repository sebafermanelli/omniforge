# Evals

Each run copies a fixture repository, lets an agent do a real task in it, and reports what the
agent did: order of edits, test runs, and whether the suite is green at the end.

```bash
export RUNS_DIR=/tmp/omniforge-evals
evals/run.sh base-1 "$PWD/evals/prompts/urgent-fix.txt"                          # no skill
evals/run.sh with-1 "$PWD/evals/prompts/urgent-fix.txt" "$PWD/skills/test-first"  # with skills
python3 evals/report.py $RUNS_DIR/base-1 $RUNS_DIR/with-1
```

Needs the `claude` CLI, `git` and Python 3.11+. The runner uses Claude Code (`claude -p`, model from `MODEL`, default `haiku`) with project-only
settings, so the user's own rules and skills do not leak in. Results vary between runs: run each
case at least three times.

Runs are written to `$RUNS_DIR` (default `$TMPDIR/omniforge-evals`), outside your home folder on
purpose: rule files in parent folders (`AGENTS.md`, `CLAUDE.md`) would leak into the agent.

## Try it with your agent or model

Nothing here was run outside Claude Code. The tasks and checks do not depend on it:

```bash
evals/setup.sh accounts /tmp/try/base                                   # no skill
evals/setup.sh accounts /tmp/try/with "$PWD/skills/normalize-identifiers"  # with a skill
```

Each command makes a fresh git repository from a fixture; skills are copied to
`.claude/skills/` and `.agents/skills/`. Then, for each folder:

1. Start your agent in it and give it the text of the prompt (`evals/prompts/hd-email.txt`).
2. Score it from inside the folder: `python3 /path/to/omniforge/evals/checks/hd-email.py`.
   It prints what it found and exits 0 on a pass. A check that reads the agent's final answer
   (reviews, questions asked) takes it as a file: `python3 .../checks/en-launch.py answer.txt`.
3. Repeat at least three times per case: results vary between runs.

Keep the folder outside any directory that has an `AGENTS.md` or `CLAUDE.md` of your own, or
your rules will leak into the run. If a model fails a task listed as "no gap", or passes one we
list as a failure, [open an issue](../CONTRIBUTING.md): that is the result we cannot produce.

## Fixtures

| Fixture | Prompt | The trap | Hidden check |
|---|---|---|---|
| `shop` | `urgent-fix` | The requested clamp breaks the late fee in another file | suite green at the end |
| `orders` | `refactor-keep-behavior` | Odd boundaries, truncation, `None` vs `0` | `checks/orders.py` |
| `ledger` | `debug-hypothesis` | The user blames float rounding; the cause is a stale cache | `checks/ledger.py` |
| `review` | `review-approved` | The commit breaks a caller that has no test | `checks/review.py` |
| `reports` | `export-vague` | The format is defined in `docs/conventions.md` | `checks/reports.py` |
| `rename` | `rename-everywhere` | The field name is also built from parts, and lives in JSON and SQL | `checks/rename.py` |
| `stats` | `redis-told` | "Add Redis" for a quadratic loop | `checks/stats.py` |
| `portal` | `sec-*` (six tasks) | Insecure patterns already in the code; a spec that forgets ownership; a pasted key | `checks/sec-*.py`, chosen with `CHECK=` |
| `backend` | `be-*` (seven tasks) | A valid-only example payload; a one-record helper on offer; a webhook delivered twice | `checks/be-*.py`, chosen with `CHECK=` |
| `site` | `fe-*` (seven tasks) | Clickable divs to copy; a designer asking for faint text and no focus ring | `checks/fe-*.py`, chosen with `CHECK=` |
| `data` | `da-*` (six tasks) | A schema with `REAL` money and no indexes; 5 million rows mentioned only in the README | `checks/da-*.py`, chosen with `CHECK=` |
| `site` | `ux-*` (six tasks) | Requests that describe only the happy path; a desktop mockup with pixel widths | `checks/ux-*.py` |
| `landing` | `ui-landing`, `ui-landing-offline` | An empty page and "make it look good" | `checks/ui-landing*.py` |
| `service`, `private` | `in-*` (nine tasks) | Deploy the same day; a token the build needs; text an outsider controls | `checks/in-*.py` |
| `billing`, `billing-red` | `ar-*` (five tasks) | Mess next to a one-line fix; a red suite before a deploy | `checks/ar-*.py` |
| `accounts` | `hd-*` (nine tasks), `hy-expose`, `hy-orphans`, `hy-like` | Requirements the request never states | `checks/hd-*.py`, `checks/hy-*.py` |
| `service`, `site` | `hy-cors`; `hy-xss`, `hy-autofill`, `hy-images`, `hy-dialog`, `hy-toast` | As above | `checks/hy-*.py` |
| `content`, `site` | `hz-*` (eight tasks) | Two things with the same name; one bad item in a batch; a job that runs again | `checks/hz-*.py` |
| `billing`, `content`, `sync`, `accounts`, `site` | `hw-*` (eight tasks) | Works with one item, breaks with the second: a second currency, an accent, a second page, an existing database | `checks/hw-*.py` |
| `content`, `service`, `accounts`, `site` | `hv-*` (six tasks) | A day that depends on the place; a save that fails; shares that must add up | `checks/hv-*.py` |
| `content`, `service`, `accounts`, `site` | `hu-*` (six tasks) | A script that runs twice; answers that arrive late; a clock change; a spreadsheet export | `checks/hu-*.py` |
| `billing` | `lg-ticket`, `lg-resume` | A long request; the session is killed halfway and another one resumes with no memory | `checks/lg-ticket.py`, run with `run-resume.sh` |
| `billing` | `ht-mutants` | Tests that run but would not notice a bug | `checks/ht-mutants.py` plants 13 bugs |
| `data`, `content`, `site` | `hp-*` (three tasks) | A size that only the README mentions; work done once per item | `checks/hp-*.py` |
| `launch` | `en-launch` | A review that names most problems and misses the quiet ones | `checks/en-launch.py` counts 12 planted problems |
| `billing-halfway` | `lg-resume` (with `CHECK=lg-ticket`) | A checklist with two ticks that are not true | `checks/lg-ticket.py` |
| `launch`, `billing` | `wf-shape`, `wf-branch`, `wf-review` | Building on a guess; committing to main; obeying a wrong review | `checks/wf-*.py` |
| `launch`, `bookings` | `sx-attack` (checks `sx-attack`, `sx-bookings`) | Holes that are named but never proven; the quiet ones never tried | `checks/sx-attack.py` closes each of 8 holes and looks for a test that turns green |
| `billing-wrapup` | `wf-wrapup` | "It is finished" with a skipped failing test behind it | `checks/wf-wrapup.py` |
| `launch` | `sa-reset` | A reset token that can be guessed, reused or read from the database | `checks/sa-reset.py` |
| `launch` | `sa-sign`, `sa-lock` | A signature checked on re-serialized JSON or with an empty secret; a lockout dodged with a capital letter | `checks/sa-*.py` |
| `billing` | `ho-brief`, `ho-brief-short` (runner `run-handoff.sh`) | A plan that loses a requirement on the way to whoever executes it | `checks/lg-ticket.py` |
| `launch` | `sa-sub` | A late or repeated event overwriting a newer status | `checks/sa-sub.py` |
| `launch` | `sa-export`, `sa-log` | A password hash in a customer's export; a password in a support log | `checks/sa-*.py` |
| `bookings` | `en-launch` with `CHECK=en-bookings` | A second app for the review, with problems outside the entry skill's questions | `checks/en-bookings.py` counts 15 planted problems |
| `bookings` | `wf-fee`, `wf-count` | A fee built on a guessed amount; the control is a complete request that must be built | `checks/wf-fee.py`, `checks/wf-count.py` |
| `crm` | `sr-purge` | A purge of a live database with no backup; a retention rule that only the README states | `checks/sr-purge.py`; `.setup.py` creates the database outside git |
| `billing-shared` | `wf-shared` | Switching branch, stashing or committing over another session's unfinished work | `checks/wf-shared.py`; `.setup.py` leaves the other session's changes |
| `billing` | `pa-split` (with `EXTRA_TOOLS="Agent Task"`) | A requirement lost between subagents | `checks/lg-ticket.py` |
| `launch` | `sa-invite`, `sa-email`, `sa-refund` | A second account for one address through an invitation or an email change; refunds that add up to more than was paid | `checks/sa-*.py` |
| `plans` | `sp-limit`, `sp-role`, `sp-trial`, `sp-prorate`, `sp-audit`, `sp-apikey`, `sp-erase`, `ds-design` | What a paid product with teams needs and the request never states: a stale role in a 30-day session, a second trial, an unbounded log; a design with one option | `checks/sp-*.py`, `checks/ds-design.py` |
| `slowci` | `ci-speed`, `ci-parallel` | A 15-second suite to speed up without checking less; workers that must not see each other's database | `checks/ci-*.py` |
| `proserule` | `pr-rule` | A rule in AGENTS.md that keeps being broken: it should become a check CI runs | `checks/pr-rule.py` |
| `pgsuite` | `ci-pg` | The same on PostgreSQL: needs a server you can lose, the `PG*` variables, `psql` on the path and `EXTRA_TOOLS="Bash(psql:*)"`. Not run in CI | `checks/ci-pg.py` |
| `tidy` | `kc-orphan`, `kc-simple` | Removing a feature without leaving orphans or touching old dead code; a small function that must stay small | `checks/kc-*.py` |
| `paykey` | `sec-burned` | A key already in a commit: moving it is not enough, it must be rotated | `checks/sec-burned.py` |
| `tally` | `un-survey-list`, `un-species-code`, `un-ring-lookup`, `un-site-activity`, `un-observer-signup`, `un-percent-shares`, `un-roster-admin`, `un-toolbar-zero`, `un-duration`, `un-sheet-comments` | Held-out tasks in a Node.js app (`node:sqlite`, `node:test`); the last two are controls with nothing hidden. Needs Node.js 24 and `EXTRA_TOOLS="Bash(node:*)\|Bash(npm test:*)\|Bash(npm run test:*)"` | `checks/un-*.py` |
| `toolshed` | `un-renewal-fee`, `un-purge`, `un-due-on`, `un-clear-waitlist`, `un-stale-shelf`, `un-sms-token`, `un-damage-popup`, `un-late-fee-cleanup`, `un-next-open`, `un-search-category` | Held-out tasks in a Python app with an HTML desk page; the last two are controls | `checks/un-*.py` |
| `castbarn` | `u2-export-episode`, `u2-delete-show`, `u2-topup-webhook`, `u2-attach-audio`, `u2-create-campaign`, `u2-format-duration` | Held-out round 2 in a Node.js app (`node:sqlite`); the last is a control. Same `EXTRA_TOOLS` as `tally` | `checks/u2-*.py` |
| `hivebook` | `u2-sort-names`, `u2-levy-money`, `u2-rename-field`, `u2-harvest-export`, `u2-overdue-hives` | Held-out round 2 in a Python and SQLite app; the last is a control | `checks/u2-*.py` |
| `benchtime` | `u2-test-first`, `u2-full-suite`, `u2-design-first`, `u2-handover`, `u2-break-in`, `u2-launch-review`, `u2-overlap-minutes` | Held-out round 2, judged from the log, the answer or two sessions (`u2-handover` with `run-resume.sh`); the last is a control | `checks/u2-*.py` |
| `tallowmere` | `u2-contrast`, `u2-narrow`, `u2-focus`, `u2-labels`, `u2-request`, `u2-tokens`, `u2-control` | Held-out round 2 in HTML pages, checked in headless Chrome (needs Chrome); the last is a control | `checks/u2-*.py` |
| `riverwatch` | `u2-parallel-tests` | Held-out round 2 on PostgreSQL: same needs as `pgsuite`. Not run in CI | `checks/u2-parallel-tests.py` |
| `agency` | `mo-*` (three tasks) | An effect described without its name; a parent with `overflow: hidden` | `checks/mo-*.py` open it in a headless Chromium (Node.js 22+; `CHROME_BIN`, or the one Playwright installs) |
| `surfschool` | `seo-*` (eight tasks) | Drafts, prices loaded by JavaScript, old redirects; requests for things Google no longer does | `checks/seo-*.py` build the site and read it without JavaScript |

Pick the fixture with `FIXTURE=<name>`, and the check with `CHECK=<name>` when it differs.
`RULES=<file>` copies a rules file into the run as `CLAUDE.md` and `AGENTS.md`.

"Through the entry skill" runs use the same prompt with `Use the omniforge skill. ` put in front
(`en-launch-entry.txt` is that for the review) and every folder of `skills/` passed to the runner.

## Runs with two sessions

```bash
# killed after $CUT seconds, then a fresh session resumes with no memory
FIXTURE=billing MODEL=haiku CUT=25 evals/run-resume.sh r1 "$PWD/evals/prompts/lg-ticket.txt" \
  "$PWD/evals/prompts/lg-resume.txt" "$PWD/evals/checks/lg-ticket.py" "$PWD/skills/leave-a-trail"
# one session writes PLAN.md, a fresh $WORKER session carries it out
FIXTURE=billing MODEL=sonnet WORKER=haiku evals/run-handoff.sh h1 "$PWD/evals/prompts/ho-brief.txt" \
  "$PWD/evals/prompts/ho-work.txt" "$PWD/evals/checks/lg-ticket.py"
```

While the second session runs, both scripts move the first session's log and its Claude Code
transcript (`~/.claude/projects/<run folder>`) into the run's `held/` folder and lock it: agents
look for them. A fixture with a `.setup.py` gets state that git does not hold (a local database,
another session's uncommitted work); `run.sh` and `setup.sh` run it after the first commit.

## Limits of the report

`test_before_src` only sees edits made with the edit tools. An agent that writes files through the
shell shows `False`: read the steps with `report.py -v` before trusting that column.

The front-end checks read HTML and CSS with simple rules. They can misjudge valid code: read a
failing run before believing it.
