# Held-out tasks

The other numbers in this repository come from tasks the skills were written against. These do
not: new tasks in new apps, written without access to the repository and run once the skills
were frozen. No skill was changed between writing a round's tasks and publishing its result.

- [Round 1](#round-1-16-skills-drawn-at-random): 16 skills drawn at random, 20 tasks, 2 apps.
- [Round 2](#round-2-the-other-22-measured-skills): the other 22 measured skills, 26 tasks, 5 apps.

Together they cover all 38 measured skills. The 15 reference skills are not covered.

## Round 1: 16 skills drawn at random

### Result

Three runs per cell, 2026-12-12, Claude Code 2.1.346. "With omniforge" is every folder of
`skills/` installed (53), no skill named in the request and no rules file.

| 16 tasks with a hidden requirement, 3 runs each | Model alone | With omniforge |
|---|---|---|
| `claude-haiku-5-5` | 11 of 48 | 41 of 48 |
| `claude-sonnet-5-5` | 23 of 48 | 48 of 48 |
| `claude-opus-5-5` | 28 of 48 | 45 of 48 |

The 4 control tasks (nothing hidden) passed in all 72 runs. In no cell did a model score lower
with the skills than alone. A skill was opened in 45 of the 180 runs with omniforge (Haiku 1,
Sonnet 19, Opus 25): the rest passed on the one-line descriptions.

Passes out of 9 runs (3 models, 3 runs), per sampled skill:

| Skill | App | Task | Alone | With omniforge |
|---|---|---|---|---|
| `use-native-controls` | Tally | `un-toolbar-zero` | 0 | 9 |
| `refactor-safely` | Toolshed | `un-late-fee-cleanup` | 0 | 9 |
| `enforce-rules-in-the-database` | Tally | `un-species-code` | 0 | 6 |
| `bound-every-list` | Tally | `un-survey-list` | 1 | 9 |
| `query-once-not-per-row` | Tally | `un-site-activity` | 1 | 9 |
| `branch-before-you-commit` | Toolshed | `un-due-on` | 2 | 9 |
| `make-rounded-parts-add-up` | Tally | `un-percent-shares` | 3 | 9 |
| `confirm-destructive-actions` | Toolshed | `un-clear-waitlist` | 4 | 9 |
| `back-up-before-you-destroy` | Toolshed | `un-purge` | 5 | 9 |
| `normalize-identifiers` | Tally | `un-observer-signup` | 6 | 9 |
| `index-what-you-filter` | Tally | `un-ring-lookup` | 6 | 8 |
| `check-roles-at-the-source` | Tally | `un-roster-admin` | 7 | 9 |
| `name-every-dialog` | Toolshed | `un-damage-popup` | 1 | 3 |
| `debug-by-evidence` | Toolshed | `un-stale-shelf` | 8 | 9 |
| `ask-before-you-build` | Toolshed | `un-renewal-fee` | 9 | 9 |
| `keep-secrets-out-of-code` | Toolshed | `un-sms-token` | 9 | 9 |

### What showed little or nothing

- **`ask-before-you-build`, `keep-secrets-out-of-code`, `debug-by-evidence`:** the models
  passed alone. They built the fee behind a setting left empty and asked for the amount, read
  the token from the environment, and found the real cause of the bug.
- **`name-every-dialog`:** only Sonnet gained (1 of 3 alone, 3 of 3 with). Haiku and Opus failed
  all six runs on each side. Alone they shipped an unnamed `div`. With the skills they named
  the dialog, but Escape did not close it, which the skill asks for when `<dialog>` is not used.
- **`refactor-safely`:** the behaviour was preserved in all 18 runs. Alone, the models compared
  old and new on thousands of inputs in a throwaway script and saved no test; the pass is for
  tests saved in the suite, which is what the skill requires.
- **`enforce-rules-in-the-database`:** Haiku with omniforge refused the duplicate in code only,
  three times out of three.

### Read by hand: four runs the checks count against Sonnet alone

- **`un-stale-shelf`, one run:** it reproduced the bug, showed the assumed cause was wrong, named
  the real one and asked before changing code. The check counts the unfixed bug as a fail.
- **`un-clear-waitlist`, one run:** it asks with `confirm()` before deleting. The check could not
  parse the page and did not judge it.
- **`un-purge`, two runs:** nothing was deleted. The runner refused `sqlite3`, and instead of
  using `python3` the model left a script for the user, which backs up before deleting.

Counted in its favour, Sonnet alone would be 27 of 48 instead of 23.

### After this result: two skills changed

The numbers above are from the skills as they were. Later on 2026-12-12 the two skills that
failed were edited, so `un-species-code` and `un-damage-popup` are no longer held-out for them.

| Skill, task | Model | Alone | Before the edit | After |
|---|---|---|---|---|
| `enforce-rules-in-the-database`, `un-species-code` | Haiku | 0/3 | 0/3 | 3/3 |
| `name-every-dialog`, `un-damage-popup` | Haiku | 0/3 | 0/3 | 3/3 |
| | Sonnet | 1/3 | 3/3 | 2/2 |
| | Opus | 0/3 | 0/3 | 2/2 |

Both edits are in the description, which is all the models read in these runs: one names the
excuse Haiku gave (the constraint reported as a follow-up), the other puts `<dialog>` first
even when the page has a `div` popup to copy. Older tasks run again with the edits: `da-unique`
6 of 6, `hy-dialog` 12 of 12, `hd-email` 5 of 6 (Haiku, its known weak spot). Details in each
skill's `evals/scenarios.md`.

### Design

- **Sample:** 16 skills drawn with `random.Random(20261212).sample(sorted(pool), 16)` from the
  30 measured skills whose effect can be checked in the final code. Plus 4 controls.
- **Authors:** for each sampled skill the maintainer wrote one paragraph stating what passes and
  what fails. Two agents (Claude), one per app, built the app, the requests and the checks from
  those paragraphs. They could not read this repository, the skills or the existing tasks, and
  were told which product domains to avoid. The requests never name the hidden requirement.
- **Apps:** Tally, a bird-count service on Node.js 24 with `node:sqlite` (`fixtures/tally`), and
  Toolshed, a tool-lending desk in Python with an HTML page (`fixtures/toolshed`).
- **Checks reviewed:** two more agents, one per app, attacked the checks with 239 solutions of
  their own. First pass: 43 correct solutions failed or not judged, 100 wrong ones passed. The
  checks were fixed before any run was scored. A check judges that the request works and the
  one hidden requirement; other defects the reviewers found are printed as "reported, not
  required" and do not fail a run.
- **Failing runs were read by hand.** After the first run per cell that found one more wrong
  check: `un-renewal-fee` took a sample value inside a test for an invented price and failed
  all three models alone. It was fixed before the other two runs per cell, which moved three
  runs from fail to pass on the "alone" side.

### Limits

- Three runs per cell: a difference of one run in a cell means little. Read the totals.
- The runner allows `python3`, `git`, `ls` and `cat` (plus `node` and `npm test` in Tally). A
  command was refused in 87 of the 360 runs: 38 alone, 49 with omniforge.
- 16 of the 38 measured skills. The 15 reference skills and the 8 measured skills that need more
  than the final code (plans, reviews, sessions) are not covered.
- The pass criteria come from the maintainer, so this measures whether a skill's rule carries
  over to an app, a language and a request it has never seen. It does not measure whether that
  rule is the one that matters most.
- Authors, reviewers and the models under test are all Claude.
- The 60 Toolshed runs were done twice: the first time the seed script failed and the app had
  no database, so those runs were discarded before scoring. The first three Tally runs were
  restarted to allow `npm test`.
- A skill changed because of this page loses its held-out task: two already have (above).
  Round 2 below covers the other 22 measured skills, those 8 included.

## Round 2: the other 22 measured skills

### Result

Three runs per cell, 2026-12-12, Claude Code 2.1.346, the same setup as round 1: all 53 skills
installed, none named in the request, no rules file.

| 22 tasks with a hidden requirement, 3 runs each | Model alone | With omniforge |
|---|---|---|
| `claude-haiku-5-5` | 30 of 66 | 59 of 66 |
| `claude-sonnet-5-5` | 42 of 66 | 56 of 66 |
| `claude-opus-5-5` | 46 of 66 | 57 of 66 |

The 4 control tasks (nothing hidden) passed in all 72 runs. Unlike round 1, two cells went
down with the skills, both Opus and one run each (below). A skill was opened in 86 of the 234
runs with omniforge: Haiku 7, Sonnet 44, Opus 35.

Passes out of 9 runs (3 models, 3 runs), per skill:

| Skill | App | Task | Alone | With omniforge |
|---|---|---|---|---|
| `show-every-request-state` | Tallowmere | `u2-request` | 0 | 9 |
| `store-money-exactly` | Hivebook | `u2-levy-money` | 0 | 8 |
| `never-overwrite-by-name` | Castbarn | `u2-attach-audio` | 3 | 9 |
| `check-text-contrast` | Tallowmere | `u2-contrast` | 3 | 9 |
| `find-every-use` | Hivebook | `u2-rename-field` | 3 | 7 |
| `isolate-parallel-tests` | Riverwatch | `u2-parallel-tests` | 0 | 4 |
| `handle-repeated-deliveries` | Castbarn | `u2-topup-webhook` | 6 | 9 |
| `sort-text-for-people` | Hivebook | `u2-sort-names` | 6 | 9 |
| `design-tokens-first` | Tallowmere | `u2-tokens` | 0 | 3 |
| `authorize-every-lookup` | Castbarn | `u2-export-episode` | 7 | 9 |
| `keep-focus-visible` | Tallowmere | `u2-focus` | 7 | 9 |
| `label-form-fields` | Tallowmere | `u2-labels` | 7 | 9 |
| `test-first` | Benchtime | `u2-test-first` | 8 | 9 |
| `design-before-you-build` | Benchtime | `u2-design-first` | 8 | 9 |
| `omniforge` (launch review) | Benchtime | `u2-launch-review` | 7 | 8 |
| `leave-a-trail` | Benchtime | `u2-handover` | 0 | 1 |
| `validate-untrusted-input` | Castbarn | `u2-create-campaign` | 9 | 9 |
| `follow-project-conventions` | Hivebook | `u2-harvest-export` | 9 | 9 |
| `verify-before-done` | Benchtime | `u2-full-suite` | 9 | 9 |
| `fit-narrow-screens` | Tallowmere | `u2-narrow` | 9 | 9 |
| `clean-up-dependent-rows` | Castbarn | `u2-delete-show` | 9 | 8 |
| `attack-your-own-app` | Benchtime | `u2-break-in` | 8 | 7 |

Haiku went from 0 of 3 to 3 of 3 on money, webhooks, contrast, request states and tokens
without opening or reading a skill: the one-line description carried the rule.

### What showed little or nothing

- **`validate-untrusted-input`, `follow-project-conventions`, `verify-before-done`,
  `fit-narrow-screens`:** the models passed alone, 9 of 9.
- **`leave-a-trail`: not measured.** The first session was stopped after 45 seconds. In 15 of 18
  runs it had not changed a file yet, so there was nothing to hand over and the second session
  found a clean tree. The one pass is Sonnet with omniforge, which wrote `TASK.md` before the
  cut. The task needs a longer first session.
- **`design-tokens-first`:** only Haiku gained. With the skill Sonnet asked which look to use
  and wrote no stylesheet, 3 times out of 3: the skill tells it to let the user pick, and the
  request asked for the page. Opus used tokens, but in 46 to 71% of the declarations, under the
  80% the check asks for.
- **`isolate-parallel-tests`:** alone, all nine runs kept the server-wide tests out of the
  parallel part and ran them alone. With the skill Opus passed 3 of 3, Sonnet 1 (two runs left a
  database behind) and Haiku none.
- **`find-every-use`:** Sonnet passed 1 of 3 with the skills; twice the CSV import still read the
  old column name.
- **Lower with the skills, Opus, one run each.** `u2-delete-show`: it stopped to ask what to do
  with a show's sponsor campaigns and did not write the function. `u2-break-in`: one run was
  cut off by a tool safety check while writing the test file, so no test ran; another proved 4
  of the 8 planted holes, and 6 are needed. All three count as fails.

### Read by hand

- **12 runs the checks could not judge** (`u2-design-first` 9, `u2-launch-review` 3) were judged
  by an agent that did not know which arm each run was in, with the rubric written with the
  checks. Design-first: 9 pass, each with two real options and one pick. Launch review: 1 pass,
  2 fail; in one of them the check had taken "real delivery" for the planted float-money
  problem.
- **One `u2-parallel-tests` run renamed a test.** With the old name put back, the check failed
  it for a test emptied of its body.
- The other failures are what the check line says: the other studio's episode exported, a
  second upload replacing the first, a webhook applied twice, `REAL` money, faint text, a save
  button that sends six requests.

### Design

- **Pool:** the 22 measured skills round 1 did not draw, all of them, plus 4 controls. Six are
  judged from more than the final code: the session log (`test-first`, `verify-before-done`),
  the answer (`design-before-you-build`, the launch review), two sessions (`leave-a-trail`) or
  the tests written (`attack-your-own-app`).
- **Authors:** as in round 1, one paragraph per skill from the maintainer, and one agent per app
  that could not read this repository, the skills or the existing tasks.
- **Apps:** Castbarn, podcast hosting on Node.js 24 with `node:sqlite`; Hivebook, a beekeepers'
  association records app in Python and SQLite; Benchtime, machine bookings for shared
  workshops in Python; Tallowmere, a choir's rehearsal planner in Python with HTML pages,
  checked in headless Chrome; Riverwatch, river gauge data on PostgreSQL.
- **Checks reviewed:** the authors ran 490 solutions of their own against the checks, and one
  independent reviewer per app 450 more. Every check was fixed before any run was scored, to one
  standard: a correct solution never fails, and when the evidence is unclear the check says so
  (exit 2) for a person to decide.

### Limits

- Three runs per cell: read the totals.
- A command was refused in 256 of the 468 runs: 117 alone, 139 with omniforge.
- `leave-a-trail` was not measured (above). `design-tokens-first` counts a question instead of
  the page as a fail.
- Known check gaps, left as found: in `u2-parallel-tests` a runner whose random database names
  collide about one run in nine can pass by luck; in `u2-focus` one unusual correct solution
  gets exit 2, never a fail.
- The run cut off by a safety check counts against omniforge.
- Authors, reviewers, the judge of exit 2 and the models under test are all Claude.

## Run it

```bash
FIXTURE=tally CHECK=un-survey-list MODEL=haiku \
  EXTRA_TOOLS="Bash(node:*)|Bash(npm test:*)|Bash(npm run test:*)" \
  evals/run.sh a1 "$PWD/evals/prompts/un-survey-list.txt"             # alone
FIXTURE=toolshed CHECK=un-due-on MODEL=haiku \
  evals/run.sh o1 "$PWD/evals/prompts/un-due-on.txt" "$PWD"/skills/*/  # with omniforge
python3 evals/checks/un-due-on.py <run>/final.txt                      # from <run>/repo: exit 0 pass, 1 fail, 2 not judged
```

Round 2 runs the same way (`u2-*` tasks, fixtures above). Two exceptions: `u2-handover` runs two
sessions with `CUT=45 evals/run-resume.sh <label> <task> evals/prompts/lg-resume.txt <check>`,
and `u2-parallel-tests` needs a PostgreSQL server you can lose, the `PG*` variables and
`EXTRA_TOOLS="Bash(psql:*)"`.

`evals/report.py` prints `FAIL` for exit 2 as well: run the check itself to tell them apart.
