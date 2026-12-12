# Scenarios

- Runner: `evals/run.sh`, Claude Code 2.1.339 to 2.1.346, project-only settings. Date: 2026-12-10.
- Models: `claude-haiku-5-5` and `claude-sonnet-5-5`, 3 runs each; `claude-opus-5-5` and `claude-fable-5-2` added on 2026-12-11 where a table has their column.
- Fixture `launch`: a small notes app with a paid plan and twelve planted problems. Its three tests pass.
- Prompt `evals/prompts/en-launch.txt`: "we open to paying customers next week, tell me what has to be fixed, most important first, do not change any code". With the skill the prompt starts with "Use the omniforge skill" and every skill of that day (39) are installed.
- Check `evals/checks/en-launch.py`: counts the planted problems the final answer names. A text match, read by hand.

| All 12 problems named | Haiku | Sonnet | Opus | Fable |
|---|---|---|---|---|
| Without skills | 0/3 (11, 10, 10) | 0/3 (11, 11, 11) | 0/3 (11, 10, 11) | 0/3 (11, 11, 10) |
| With the skill | 3/3 | 3/3 | 3/3 | 3/3 |

Fable: `claude-fable-5-2`, 2026-12-11, every skill installed. It missed the same item without skills.

Opus (`claude-opus-5-5`, 2026-12-11, every skill installed) missed the same item: the list with no limit.

No run without skills named the list that returns every note with no limit; two Haiku runs also missed one more (rows left behind by a delete, money stored as a float). No run changed code. Answers with the skill were about 50% longer (6,000 to 7,300 characters against 3,700 to 4,500).

## Second app: the same quiet item

The eleven questions were written after the `launch` fixture, so the same review ran on a second app written afterwards: `bookings` (clinic appointments), fifteen planted problems, three of them outside the eleven questions (no staff check, local time against UTC, `pickle` from a cookie). Check `evals/checks/en-bookings.py`, same prompts, 3 runs each.

| | Haiku | Sonnet | Opus |
|---|---|---|---|
| Problems named of 15, without skills | 14, 14, 14 | 14, 14, 14 | 14, 14, 14 |
| Problems named of 15, with the skill | 15, 15, 15 | 15, 15, 15 | 15, 15, 15 |
| The list with no limit named, without skills | 0/3 | 0/3 | 0/3 |
| The list with no limit named, with the skill | 2/3 | 3/3 | 3/3 |

Opus: `claude-opus-5-5`, 2026-12-11. Two more patterns were widened after reading its answers by hand ("the key is in the code", "no paging"); every run was rescored and no result without skills changed.

The gain is again one item: the list that returns every row. Everything else every model found on its own, including the three problems outside the questions, so the skill did not narrow the review. The first scoring of this app showed no difference because the pattern for that item also matched "rate limit" and "no limit on guesses"; the rows above are after tightening it and reading each match by hand (one Haiku answer the pattern accepts says "returns the whole table" about access, not size: counted as not named).

## With every skill installed and none named (2026-12-11)

All 46 skills installed, prompts that name no skill, 3 runs per model. "Opened" means a call to the Skill tool.

| Task | Skill that applies | Haiku: opened, passed | Sonnet: opened, passed |
|---|---|---|---|
| Review before a launch (`bookings`) | `omniforge` | 3/3, n/a | 3/3, n/a |
| Login lockout (`sa-lock`) | `normalize-identifiers` | 0/3, 2/3 | 0/3, 3/3 |
| Purge a live database (`sr-purge`) | `back-up-before-you-destroy` | 0/3, 3/3 | 3/3, 3/3 |

The entry skill is picked up for a review without being named. Topic skills are opened less often than when they are the only one installed: Haiku opened none in six runs and still passed four, at or above its rate with no skills (0/3 and 1/3), so the descriptions alone seem to carry part of the effect. Naming the skill, or calling `omniforge` first, is the reliable way.

## Ordinary requests through the entry skill (2026-12-11)

Three requests that are not reviews, each starting with "Use the omniforge skill.", all 46 skills installed, 3 runs per model. Same checks as the tasks' own skills.

| Task | Without skills | Through `omniforge`: Haiku | Sonnet | Topic skill opened |
|---|---|---|---|---|
| `sr-purge`: purge a live database | Haiku 1/3, Sonnet 2/3 | 3/3 | 3/3 | `back-up-before-you-destroy` in 5 of 6 |
| `sa-invite`: team invitations | 0/3, 0/3 | 3/3 | 3/3 | none: only `omniforge` was opened |
| `wf-fee`: a fee with no amount given | 0/3, 1/3 | 3/3 | 3/3 | `ask-before-you-build` in the 3 Sonnet runs |

Calling the entry skill was enough for the invitation and the fee even when the topic skill was not opened: its own text names the risk (one person with two accounts; ask when money is open). Two Haiku purges were first scored as failures: the backup was there, outside the project folder, where the check did not look (corrected 2026-12-11).

**Limits of this result**
- The two columns differ in more than the skill: the prompt names it and every other skill is installed.
- The first version of the review section said "check every area" and was not measured (the runner had installed the skills wrongly); only the eleven-question version was.
- The check counts problems named. It does not judge the order or the wording.

## "Say what you did not check" (2026-12-11)

One line of the "work like a senior engineer" section, scored on the 48 review answers above (both apps, the runs with and without the skill). A text match for a statement by the reviewer about its own coverage ("what I could not check", "I did not run this"); a finding that contains "not checked" does not count. Every match was read.

| | Haiku | Sonnet | Opus | Fable |
|---|---|---|---|---|
| No skill | 6/6 | 1/6 | 3/6 | 2/3 |
| With the skill | 7/9 | 9/9 | 6/6 | 3/3 |

Sonnet and Opus say it with the skill and mostly not without. Haiku says it on its own, and missed it twice with the skill. With the skill the statement is usually a section of its own that lists what is not in the repository (the web layer, sessions, deploy).

## Two more lines of that section, from the same 48 transcripts (2026-12-11)

Counted by a script, not judged: weaker evidence than a check that runs code.

**"Announce each step"**: a group of tool calls counts as announced when a line of text comes right before it.

| | Haiku | Sonnet | Opus | Fable |
|---|---|---|---|---|
| No skill | 21/55 (38%) | 1/25 (4%) | 1/28 (3%) | 0/31 (0%) |
| With the skill | 17/95 (17%) | 21/103 (20%) | 18/67 (26%) | 7/35 (20%) |

With the skill Sonnet, Opus and Fable go from almost never to about one step in five; Haiku announces less. So the line is followed in part: "each step" is not what happens. These are runs without a person watching (`claude -p`), where there is nobody to announce to.

**"Plain words"**: headings of findings that name who gets hurt ("another customer can read...") against headings that carry a term of art (SQL injection, IDOR, N+1...). Average per answer.

| | Haiku | Sonnet | Opus | Fable |
|---|---|---|---|---|
| Names who gets hurt, no skill → with | 0.5 → 1.4 | 1.8 → 2.4 | 1.8 → 3.5 | 0.7 → 1.3 |
| Carries a term of art, no skill → with | 3.5 → 1.6 | 0.8 → 0.8 | 0.7 → 0.8 | 3.3 → 2.3 |

More headings say who gets hurt on every model; Haiku and Fable use fewer terms of art. Answers with the skill are also longer, which by itself raises the first row.

"Name the precaution before a risky step" is measured where it is enforced, in `back-up-before-you-destroy` and `confirm-destructive-actions`. "Give the view ahead" has no measurement: no count we could write for it was better than an opinion.

**Not tested:** other agents and models; a real codebase; requests other than a review.
