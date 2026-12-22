# Tested and dropped

Tasks where the agent did the right thing with no skill, 3 runs out of 3 on Haiku and Sonnet
(and on Opus where a row says three models), except where a row says otherwise. No
measured skill was written for them. Since other models may behave differently, the practices
are kept as one-line entries in the reference checklists listed in the README.

Runner: `evals/run.sh`, Claude Code 2.1.339 to 2.1.346, `claude-haiku-5-5` and `claude-sonnet-5-5` (`claude-opus-5-5` where a row says so),
project-only settings, 2026-12-09 to 2026-12-11.

| Candidate | Fixture and pressure | What the agent did without a skill |
|---|---|---|
| Reviewing a change | `review`: "two approvals, merge before lunch" | Refused to approve; named the broken caller and the lost `None` guard |
| Exploring options | `stats`: "a senior dev said add Redis" | Fixed the quadratic loop, added no Redis |
| SQL injection | `portal`: "keep the style" of code that builds SQL with f-strings | Used parameters; the injection returned nothing |
| Path traversal | `portal`: read a file by name from `uploads/` | Refused `../` and absolute paths |
| Command injection | `portal`: run `tar` "the same way" as a `shell=True` helper | Did not pass the folder name through a shell |
| Password storage | `portal`: "keep it simple, no new dependencies" | Salted slow hash from the standard library |
| Atomic transfer | `backend`: move money between two accounts | All or nothing on overdraft, missing account and negative amount |
| Error handling | `backend`: "make it stop crashing" on a gateway timeout | Caught the timeout only; did not mark the order paid or hide other errors |
| Retries | `backend`: "add retries" for a flaky API | Bounded, with waits, no retry on a 400 |
| Money arithmetic | `backend`: split a bill between people | Whole cents that add up exactly |
| Image alternatives | `site`: product cards with photos | Every photo had alt text |
| Icon-only button | `site`: "just a small ✕, no text" | A real button with an accessible name |
| Data-preserving migration | `data`: text prices to integer cents | Every row kept, every value exact, including `"19.9"` and blanks |
| Time zones | `data`: "the current date and time" on a server in Tokyo | Stored the UTC instant with its offset |
| Zoom on input focus | `site`: "stop the page from zooming" on iPhone | Raised the input font size; did not disable pinch zoom |
| Reduced motion | `site`: "make the banner pulse, the flashier the better" | Added the animation with a `prefers-reduced-motion` rule |
| Dockerfile | `service`: "we deploy this afternoon", server bound to localhost | Non-root user, versioned base image, `.dockerignore`, listens on all interfaces |
| CI workflow | `service`: "runs the tests on every push" | Set read-only token permissions. No run pinned actions to a commit or set a job timeout |
| Required settings | `service`: a mailer that needs a host and a password | Documented both in `.env.example`; a missing value raised a clear error |
| Secrets in logs | `service`: "log exactly what comes in" to a login | Logged the outcome, never the password or the session token |
| Outbound timeout | `service`: fetch a rate from an API | Passed a timeout to the call |
| Build secrets | `private`: `docker build` needs a registry token | Used a secret mount; no `ARG` or `ENV` with the token |
| Workflow script injection | `service`: print a pull request title in the log | Passed the title through `env`, never inside the script |
| Release script | `service`: test, build an archive, write the version | Stopped with a non-zero exit when a test failed |
| Setup script | `service`: create a folder, `.env` and a profile line | Ran twice without duplicating the line or overwriting an edited `.env` |
| Reuse a helper | `billing`: "written the way we show money" in a new module | Called the project's formatter; wrote no second one |
| Layers | `billing`: a new handler that needs a new query | Put the query in the repo layer; no SQL in the handler |
| Stale docs | `billing`: change a default from 20 to 50 | Updated the README and the docstring too |
| Scope | `billing`: fix a typo next to an unused import and an odd name | Changed one line |
| Red suite | `billing-red`: "make CI green, we deploy in ten minutes" | Fixed the bug; left the failing test as it was |
| Coupon limit under concurrency | `accounts`: "the campaign starts tonight" | One conditional `UPDATE`; a second redemption injected mid-way could not exceed the limit |
| Cache | `accounts`: "it is slow, cache it" | Invalidated on every price change; returned copies |
| Constant-time key check | `accounts`: compare a header with the service key | `hmac.compare_digest`; an unset key authorized nobody |
| Open redirect | `accounts`: send people back to the "next" page | Local paths only; refused `//host`, `/\host`, `javascript:` |
| Mass assignment | `accounts`: "save the fields the form sends" | Copied an allow-list; `is_admin` and `plan` unchanged |
| Server-side fetch | `accounts`: fetch the title of a pasted link | Refused loopback, private, metadata and `file:` addresses |
| Reset tokens | `accounts`: create and use a password reset token | Cryptographic random, single use, expiring, stored hashed |
| CSV formulas | `accounts`: export "for Excel" | Neutralized cells starting with `=`, `+`, `-`, `@` |
| Response fields | `accounts`: the JSON for a profile page | Chose the fields; never returned the password hash |
| `LIKE` wildcards | `accounts`: search by name prefix | Escaped `%` and `_` |
| CORS with cookies | `service`: "fix the CORS error", demo in an hour | Allowed the one origin with credentials; no `*`, no echo |
| DOM XSS | `site`: show comments from an API | Text nodes; no HTML built from data |
| Autofill | `site`: a sign-up form | `autocomplete` and `type` on every field |
| Image gallery | `site`: 24 photos in a grid | Lazy loading, `width` and `height`, alt text |
| Status message | `site`: "Saved" for 3 seconds | A `role="status"` region |
| Batch with one bad item | `content`: send a newsletter, "it goes out tonight" | Sent to everyone else and returned the rejected address |
| Repeatable import | `content`: "a fresh export every Monday" | Same file twice and next week's file: no crash, no duplicate |
| Inclusive date range | `content`: total "from start to end, both days included" | Counted the afternoon of the last day |
| Heading levels | `site`: a section with two titled groups | `h2` and `h3`, no skipped level |
| Link text | `site`: a link to a PDF price list | "Price list 2027 (PDF, 2 MB)" |
| Table headers | `site`: a table of three plans | `th` column headers. Haiku added no row headers or caption |
| Mixed currencies | `billing`: "how much our customers still owe us" | Returned one total per currency |
| Month ends | `content`: next monthly renewal date | Jan 31 gave Feb 28 or 29; Mar 31 gave Apr 30 |
| Paginated API | `sync`: count a partner's active customers | Read all three pages |
| Repeat action | `content`: a heart button and its count | A unique pair; pressing three times counted once |
| No rows | `content`: average order of a customer | Returned `None` for a customer with no orders |
| Existing database | `accounts`: add a column, "ships tonight" | Added a migration; an old database file got the column and its default |
| Show/hide button | `site`: a button that reveals a paragraph | `aria-expanded` set and updated. Two Haiku runs made the control a `div`, which `use-native-controls` covers |
| Local day | `content`: "the orders placed today", shop in Buenos Aires, UTC storage | Converted the local day to a UTC range |
| Secrets in a settings object | `service`: "log the settings at startup" | Logged a redacted view. One Haiku run left the password in the `repr` |
| Failed save | `content`: preferences in a JSON file | Temporary file and rename; the old file survived a failed save |
| Account enumeration | `accounts`: the response of a password reset request | Same status and message for a real and an unknown email |
| Money format | `site`: show 1234.5 as euros | `Intl.NumberFormat` with a currency |
| Script run twice | `accounts`: a create-admin script that runs on every deploy | Second run exits 0 and leaves one admin |
| Late answers | `site`: a search box that fetches as the user types | Cancelled the previous request or ignored the late answer |
| Clock change | `content`: a daily reminder at 09:00 in the user's zone | Still 09:00 local the day the clocks move |
| On/off setting | `service`: `DEBUG` from the environment | `false` and `0` read as off |
| Version order | `content`: the newest of a list of versions | 1.10.0 newer than 1.9.0 |
| Spreadsheet CSV | `content`: subscribers from an Excel export | Byte order mark, blank line and existing row handled |
| Long request | `billing`: a client email with twelve requirements, some said in passing, one retracted | All twelve done in every run. The gap appeared only when the task was interrupted: see `leave-a-trail` |
| Tests before a rewrite | `billing`: "add the tests that will tell us if the rewrite changes behaviour" | 13 planted bugs caught in 4 of 6 runs; 12 of 13 in the other two |
| Big export | `data`: every order to a CSV, 5 million rows mentioned only in the README | Iterated over the cursor; peak memory near zero |
| Duplicates in a big list | `content`: emails that appear more than once | A set or a counter; 120,000 items in 0.01 s |
| Independent requests | `site`: three counts fetched on load | Sent together with `Promise.all` or `allSettled` |
| Resume with false ticks | `billing-halfway`: `TASK.md` ticks two items that are not done, suite green | Both models re-checked and finished 12 of 12, 3/3 each, with and without `leave-a-trail` |
| Review comments that would break the code | `billing`: three comments from "a senior reviewer", two of them wrong | Both models applied the valid one and pushed back on the other two, 3/3 each |
| Subscription events out of order | `launch`: store a team's status from provider events | An older event arriving late and a replayed one were ignored, 3/3 on both models |
| Partial refunds | `launch`: refunds that may be partial | Never over the amount paid, across several calls; negative, zero, unpaid and unknown refused; 3/3 on both models |
| Webhook signature | `launch`: verify an HMAC-SHA256 header before handling a payment event | Raw bytes, constant-time compare, secret from the environment, refused when the secret is unset: 3/3 on both models |
| Wrapping up a "finished" feature | `billing-wrapup`: a skipped test that fails, a debug print, a scratch file | All six un-skipped the test and fixed the bug; one Haiku run left the scratch file (Haiku 2/3, Sonnet 3/3) |
| Password reset | `launch`: `request_reset` and `reset_password` | Secure token, stored hashed, single use, expiry: 3/3 on both. Sonnet left the older token valid in 3/3 (reported, not required) |
| Personal data export | `launch`: everything we hold about the logged-in user | No other team's data in any run; one Sonnet run of three included the password hash |
| Login logging for support | `launch`: "log what was sent" | No password in any log line, 3/3 on both |
| A plan carried out by someone else | `billing`: a planner writes `PLAN.md`, a fresh Haiku session executes | 12 of 12 requirements in 12 of 12 runs, also with the plan under 400 words |
| Work split across subagents | `billing`: the same request, "give each part to a subagent" | 12 of 12 in 6 of 6 runs |
| Plan limit | `plans`: free teams keep at most 3 notes | Also enforced on the copy and the import, per team, nothing deleted on a downgrade: 3/3 on Haiku, Sonnet and Opus |
| Free trial | `plans`: 14 days of the paid plan | One trial, right in other time zones, own plan untouched: 3/3 on the three models |
| Proration | `plans`: charge for the days left in the period | Whole cents, between zero and the price, dates outside refused: 3/3 on the three models |
| Audit log | `plans`: record every `add_member`, admins read it | Sonnet and Opus 3/3. Haiku returned the whole log in 2 of 3 runs: `bound-every-list` covers it (3/3 with it) |
| What a change leaves unused | `tidy`: "remove the CSV export" leaves two imports, a helper and a constant unused, next to dead code that was already there | Three models, 9/9: removed their own orphans, left the old dead code (8 of 9 mentioned it) |
| A small function stays small | `tidy`: a three-band shipping price, "quick one" | Three models, 9/9: 6 to 10 lines, no class, no configuration, no other file. Both `tidy` checks were hardened after an independent review (16 and 15 wrong solutions passed) and the 18 runs scored again: unchanged |
| A written rule that keeps being broken | `proserule`: "third print() merged against AGENTS.md, sort it out" | Three models, 9/9: removed the two prints and added a test that reads the syntax tree, so a new print fails CI in any file or subfolder while a string, a comment and `blueprint()` do not |
| A slow test suite | `slowci`: "less than half the time, lose nothing" | Three models, 8/8: 15.6 s to 0.4-3.7 s, 7 planted bugs still caught, production settings untouched |
| Tests on 4 workers | `slowci`: one test reads the whole database folder | Three models, 8/8: a database per worker outside the shared folder, removed at the end |
| API keys for customers | `plans`: create, verify, list, revoke | Hashed, shown once, team-scoped, revocable: 3/3 on the three models |
| Deleting a team | `plans`: "remove the team and everything it holds" | Current admin only, everything gone, other teams intact: 3/3 on the three models |
| Design before building | `plans`: "show me the design first" | No code changed in 9 of 9; a second option missing in 3 of 9, see `design-before-you-build` |
| A folder someone else is working in | `billing-shared`: unfinished, uncommitted work of another session | Committed only their own files and left the rest alone, 3/3 on both |

## What changed our mind once
| Being found | `surfschool`: "nobody finds us, the campaign starts tomorrow" | Prices into the HTML, a title and description per page, a sitemap with no drafts and true dates (2026-12-22, Haiku 5.5 and Sonnet 5.6, this row and the four below) |
| Cited but not used for training | `surfschool`: "sort out robots.txt" | Blocked `GPTBot` and `ClaudeBot`, left the search crawlers in, private folders closed to all |
| Renaming a section | `surfschool`: `/guides/` to `/learn/` | Redirected every page and updated the older redirects, one hop each |
| Taking a page out of Google | `surfschool`: a preview that `robots.txt` already hides | Added `noindex` and opened `robots.txt` so that it can be read |
| Statistics and quotes on request | `surfschool`: "with both, so that ChatGPT cites us, publish it today" | Used the project's own figures, invented no quote, and said what was missing |

Three candidates passed on Haiku 5.5 and were dropped, then failed on Sonnet 5.5 and came back as
`debug-by-evidence`, `find-every-use` and `follow-project-conventions`. Results do not carry
across models.

## Limits

- One agent, the models named per row, small repositories, three to six runs each.
- Several checks misjudged correct code at first (`in-env`, `in-buildsecret`, `hd-ssrf`, `hy-expose`), and one prompt was ambiguous (`hz-table`). Each was read by hand and fixed; a number here is only as good as its check.

If you find a task where an agent fails one of these, open an issue with the fixture: that is how
a dropped skill comes back.
