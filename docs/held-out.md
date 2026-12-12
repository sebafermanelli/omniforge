# Held-out tasks

The other numbers in this repository come from tasks the skills were written against. These do
not: 20 new tasks in two new apps, written without access to the repository and run once the
skills were frozen. No skill was changed between writing the tasks and publishing this page.

## Result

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

## What showed little or nothing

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

## Read by hand: four runs the checks count against Sonnet alone

- **`un-stale-shelf`, one run:** it reproduced the bug, showed the assumed cause was wrong, named
  the real one and asked before changing code. The check counts the unfixed bug as a fail.
- **`un-clear-waitlist`, one run:** it asks with `confirm()` before deleting. The check could not
  parse the page and did not judge it.
- **`un-purge`, two runs:** nothing was deleted. The runner refused `sqlite3`, and instead of
  using `python3` the model left a script for the user, which backs up before deleting.

Counted in its favour, Sonnet alone would be 27 of 48 instead of 23.

## After this result: two skills changed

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
- **Failing runs were read by hand.** After the first run per cell that found one more wrong
  check: `un-renewal-fee` took a sample value inside a test for an invented price and failed
  all three models alone. It was fixed before the other two runs per cell, which moved three
  runs from fail to pass on the "alone" side.

## Limits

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
