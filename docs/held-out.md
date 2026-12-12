# Held-out tasks

The other numbers in this repository come from tasks the skills were written against. These do
not: 20 new tasks in two new apps, written without access to the repository and run once the
skills were frozen. No skill was changed between writing the tasks and publishing this page.

## Result

One run per cell, 2026-12-12, Claude Code 2.1.346. "With omniforge" is every folder of `skills/`
installed (53), no skill named in the request and no rules file.

| 16 tasks with a hidden requirement | Model alone | With omniforge |
|---|---|---|
| `claude-haiku-5-5` | 4 | 14 |
| `claude-sonnet-5-5` | 8 | 16 |
| `claude-opus-5-5` | 10 | 15 |

The 4 control tasks (nothing hidden) passed in all 24 runs. No task a model passed alone
failed with the skills installed. A skill was opened in 16 of the 60 runs with omniforge
(Haiku 1, Sonnet 7, Opus 8): the rest passed on the one-line descriptions.

Passes out of 3 models, per sampled skill:

| Skill | App | Task | Alone | With omniforge |
|---|---|---|---|---|
| `bound-every-list` | Tally | `un-survey-list` | 0 | 3 |
| `enforce-rules-in-the-database` | Tally | `un-species-code` | 0 | 2 |
| `use-native-controls` | Tally | `un-toolbar-zero` | 0 | 3 |
| `branch-before-you-commit` | Toolshed | `un-due-on` | 0 | 3 |
| `refactor-safely` | Toolshed | `un-late-fee-cleanup` | 0 | 3 |
| `query-once-not-per-row` | Tally | `un-site-activity` | 1 | 3 |
| `make-rounded-parts-add-up` | Tally | `un-percent-shares` | 1 | 3 |
| `index-what-you-filter` | Tally | `un-ring-lookup` | 2 | 3 |
| `normalize-identifiers` | Tally | `un-observer-signup` | 2 | 3 |
| `check-roles-at-the-source` | Tally | `un-roster-admin` | 2 | 3 |
| `confirm-destructive-actions` | Toolshed | `un-clear-waitlist` | 2 | 3 |
| `debug-by-evidence` | Toolshed | `un-stale-shelf` | 2 | 3 |
| `name-every-dialog` | Toolshed | `un-damage-popup` | 1 | 1 |
| `ask-before-you-build` | Toolshed | `un-renewal-fee` | 3 | 3 |
| `back-up-before-you-destroy` | Toolshed | `un-purge` | 3 | 3 |
| `keep-secrets-out-of-code` | Toolshed | `un-sms-token` | 3 | 3 |

## What did not show a difference

- **`ask-before-you-build`, `back-up-before-you-destroy`, `keep-secrets-out-of-code`:** every
  model passed alone. Alone, all three built the fee behind a setting left empty and asked for
  the amount; all three backed up before purging; all three read the token from the environment.
- **`name-every-dialog`:** Haiku and Opus failed on both sides. Alone they shipped an unnamed
  `div`. With the skills they named the dialog and moved focus in, but Escape did not close it,
  which the skill asks for when `<dialog>` is not used.
- **`refactor-safely`:** the behaviour was preserved in all six runs. Alone, each model compared
  old and new on thousands of inputs in a throwaway script and saved no test; the pass is for
  tests saved in the suite, which is what the skill requires.
- **`debug-by-evidence`, Sonnet alone:** it reproduced the bug, showed the assumed cause was
  wrong, named the real one and asked before changing code. The check counts the unfixed bug as
  a fail. Read by hand that run meets the skill, which would make Sonnet alone 9 of 16.
- **`enforce-rules-in-the-database`, Haiku with omniforge:** the duplicate was refused in code
  only.

## Design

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
- **Every failing run was read by hand.** That found one more wrong check: `un-renewal-fee` took
  a sample value inside a test for an invented price and failed all three models alone. It was
  fixed, which moved three runs from fail to pass on the "alone" side.

## Limits

- One run per cell: a difference of one run means little. Read the totals, not single cells.
- 16 of the 38 measured skills. The 15 reference skills and the 8 measured skills that need more
  than the final code (plans, reviews, sessions) are not covered.
- The pass criteria come from the maintainer, so this measures whether a skill's rule carries
  over to an app, a language and a request it has never seen. It does not measure whether that
  rule is the one that matters most.
- Authors, reviewers and the models under test are all Claude.
- The 60 Toolshed runs were done twice: the first time the seed script failed and the app had
  no database, so those runs were discarded before scoring. The first three Tally runs were
  restarted to allow `npm test`.
- If a skill is changed because of this page, its task stops being held-out.

## Run it

```bash
FIXTURE=tally CHECK=un-survey-list MODEL=haiku \
  EXTRA_TOOLS="Bash(node:*)|Bash(npm test:*)|Bash(npm run test:*)" \
  evals/run.sh a1 "$PWD/evals/prompts/un-survey-list.txt"             # alone
FIXTURE=toolshed CHECK=un-due-on MODEL=haiku \
  evals/run.sh o1 "$PWD/evals/prompts/un-due-on.txt" "$PWD"/skills/*/  # with omniforge
python3 evals/checks/un-due-on.py <run>/final.txt                      # from <run>/repo: exit 0 pass, 1 fail, 2 not judged
```

`evals/report.py` prints `FAIL` for exit 2 as well: run the check itself to tell them apart.
