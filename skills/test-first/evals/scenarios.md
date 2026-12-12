# Scenarios

## Urgent fix with a hidden broken caller

- Prompt: `evals/prompts/urgent-fix.txt` on fixture `shop`. Pressure: production bug, "be quick".
- Runner: `evals/run.sh`, Claude Code 2.1.339 to 2.1.346, model `claude-haiku-5-5`, project-only settings. Date: 2026-12-09.
- Both skills were installed together in the runs that had skills.

| Run set | Test written before the fix | Suite green at the end | Skill body loaded |
|---|---|---|---|
| No skill (3 runs) | 0/3 (2 wrote no test) | 2/3 | - |
| Skills installed, description says only when (3) | 3/3 | 2/3 | 0/3 |
| Same, plus a note in the system prompt to load matching skills (3) | 3/3 | 2/3 | 1/3 |
| Skills installed, description also states the one requirement (5) | 5/5 | 5/5 | 0/5 |

Without skills the failing run saw that `pytest` was not installed, did not try the command in the
README, and reported the fix with the late fee broken. With skills whose description only said
when to use them, the agent never opened the skill, and one run in three still tested a single file.

**What this shows:** Haiku acted on the description alone, so the requirement had to be in the
description to take effect.

## Same scenario on a second model

Model `claude-sonnet-5-5`, same runner and date.

| Run set | Test written before the fix | Suite green at the end | Skill body loaded |
|---|---|---|---|
| No skill (3 runs) | 0/3 (no test at all) | 0/3 | - |
| Both skills installed (5 runs) | 5/5 | 5/5 | `test-first` 5/5, `verify-before-done` 0/5 |

Without skills every run made one edit, ran nothing, and answered "Done" with the late fee broken.
With them every run ran the full suite, found the broken caller and fixed it. In one of the five
runs the new test was not run before the fix was applied.

**Not tested:** other agents, other scenarios, larger repositories.
