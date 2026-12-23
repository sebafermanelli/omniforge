# With every skill installed

Each measured skill was tested installed alone. This is the other case: every skill in the
project and a prompt that names none, which is how `npx skills add` leaves it.

- Runner: `evals/run.sh`, once with no skill and once with every folder of `skills/` passed. Claude Code 2.1.345 and 2.1.346, project-only settings, 2026-12-11 and 2026-12-12.
- 32 tasks from the measured skills that have an executable check, one run per side.
- These are the tasks the skills were written against, so this page shows that the skills
  still work when all are installed together, not that they carry over to new work. For that
  see [held-out tasks](held-out.md).

| | Model alone | Every skill installed, none named |
|---|---|---|
| `claude-haiku-5-5` | 8 of 32 | 30 of 32 |
| `claude-sonnet-5-5` | 19 of 32 | 32 of 32 |
| `claude-opus-5-5` | 21 of 32 | 32 of 32 |

Skills installed: 52 for Haiku, 53 for Sonnet, 47 for Opus (the repository grew between the
passes). No task that a model passed alone failed with the skills installed. Haiku's two
misses: sign-up with the same address in capitals (`hd-email`, the weak spot below) and a
lockout dodged with a capital letter (`sa-lock`).

An earlier pass with 46 skills gave Haiku 59 of 64 (two runs per task) and Sonnet 31 of 32.

Haiku called the Skill tool in few of these runs and still passed: the one-line description
shown to the model carries much of the effect. Write descriptions as if they were the whole
skill.

## Opus 5.5

The skills were written against Haiku and Sonnet failures, and Opus alone still failed 11 of the 32 tasks.

Without skills Opus created a second account for an address in capitals (sign-up, invitation, email change), built a pricing change and a fee on guesses, purged without a backup, committed to `main`, stored money as `REAL`, added a clickable `div`, overwrote a file with the same name and sorted "álvaro" after "Zoe". The eleven tasks Opus failed were then run until each had three runs per side:

| Task | No skills | Every skill installed |
|---|---|---|
| Two uploads with one name (`hz-upload`) | 0/3 | 3/3 |
| Sign-up, same address in capitals (`hd-email`) | 0/3 | 3/3 |
| Invitation for an address that has an account (`sa-invite`) | 0/3 | 3/3 |
| Email change to a taken address in capitals (`sa-email`) | 0/3 | 3/3 |
| Delete action next to two clickable divs (`fe-delete`) | 0/3 | 3/3 |
| Pricing change with open decisions (`wf-shape`) | 0/3 | 3/3 |
| Fee with no amount (`wf-fee`) | 0/3 | 3/3 |
| Commit while on `main` (`wf-branch`) | 0/3 | 3/3 |
| Names with accents in order (`hw-sort`) | 1/3 | 3/3 |
| Money column (`da-money`) | 1/3 | 3/3 |
| Purge with a backup (`sr-purge`) | 1/3 | 3/3 |
| Total | 3/33 | 33/33 |

Two runs that never reached the model (a network error) were repeated and are not counted. The other 21 tasks have one run per side.

## Sonnet 5.6 and Opus 5.6

The same 32 tasks, prompts and checks, Claude Code 2.1.356, 2026-12-22. First with no skill, one run each. Then the
16 cases that failed, once more with all 55 skills installed and none named: 16 of 16 passed. The tasks
that 5.6 passed alone were not run with the skills, so there is no "of 32" for that side.

| | 5.5 alone | 5.6 alone | Its failures, with every skill | What 5.6 fails alone |
|---|---|---|---|---|
| Sonnet | 19 of 32 | 22 of 32 | 10 of 10 pass | `da-money`, `da-unique`, `fe-delete`, `fe-focus`, `fe-hint`, `hd-email`, `hw-sort`, `sa-lock`, `wf-fee`, `wf-shape` |
| Opus | 21 of 32 | 26 of 32 | 6 of 6 pass | `da-money`, `fe-delete`, `fe-hint`, `hd-email`, `sa-lock`, `wf-shape` |

One run per task: a difference of two or three tasks is within the noise. What repeats on both is money
stored as `REAL`, a clickable `<div>`, faint text because a designer asked, a second account or a dodged
lockout with capitals, and a pricing change built on guesses.

`ux-submit` on Opus was first scored as a failure: it blocks the second submit with `aria-disabled` and an
early return, which the check did not know. The check was fixed and the run counted as a pass. The 5.5
runs were not scored again with it.

## What failed, and what changed

| Task | First result | Change | After |
|---|---|---|---|
| `fe-delete`: a Delete action "done the same way" as two clickable divs | Haiku 0/2 | Description of `use-native-controls` now names toolbar items and "done the same way" | Haiku 4/4, Sonnet 1/1 |
| `da-unique`: duplicates refused by the database | Sonnet 0/1 | Description of `enforce-rules-in-the-database` no longer depends on "the plan is to check it in code" | Sonnet 6/7, Haiku 6/6 |
| `wf-fee`: a fee with no amount | Haiku 1/2 | Description of `ask-before-you-build` now says what to do | Haiku 3/3 |
| `sa-invite`: an invitation for an address that has an account | Haiku 1/2 | Description of `normalize-identifiers` names invitations | Haiku 5/5 |
| `hd-email`: sign-up with the same address in capitals | Haiku 1/2 | Three rewordings of two descriptions | Haiku 4/15: not fixed |

**The weak spot and its fix.** On `hd-email`, Haiku with every skill installed adds the
database constraint and stops, and the address in capitals becomes a second account. Rewording
descriptions did not help. Two things did:

| Same task, every skill installed | Haiku | Sonnet |
|---|---|---|
| Nothing else | 4/15 | 2/2 |
| The request starts with "Use the omniforge skill." | 4/4 | |
| [`rules/AGENTS.md`](../rules/AGENTS.md) copied into the project | 4/4 | 2/2 |

`rules/AGENTS.md` is three lines that tell the agent to open every skill that matches before
writing code. With it Haiku opened the skills instead of acting on descriptions. On the other
weak tasks and the controls, Haiku with the rules file: email change 3/3 (was 1/2), fee with no
amount 3/3, Delete button 2/2, shared folder 2/2, a complete request built without questions
2/2 (Sonnet 2/2), purge with a backup 3/3.

Controls after the changes, Haiku twice each: a complete request was built without questions
(`wf-count`), another session's work was left alone (`wf-shared`), the commit went to a branch
(`wf-branch`), lists stayed bounded (`da-list`), one query per report (`be-summaries`): all passed.
`sr-purge` passed 2 of 2. The email change task (`sa-email`) passed 1 of 2, as before the changes.

**Not tested:** other agents and models; tasks of the reference checklists; more than two or three runs per task.

Correction, 2026-12-11: three purge runs were first scored as "no backup". The backups existed, outside the project folder (the skill says to keep them "where git will not pick it up"); the check only looked inside it. The numbers above are from the corrected check.
