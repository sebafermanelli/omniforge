# Scenarios

Reference tier. No task measures this checklist; it records what happened while the other skills in this repository were written (2026-12-09 to 2026-12-11, Claude Code, Haiku, Sonnet and Opus).

| What happened | Where it is recorded |
|---|---|
| Of the tasks written as likely failures, most showed no gap: the models already did the right thing | `docs/tested-and-dropped.md` |
| With every skill installed Haiku rarely opened a skill body and still passed 59 of 64: it acted on descriptions | `docs/full-install.md` |
| A description that said "commit on a branch" with the exception only in the body: Haiku switched a shared folder's branch in 2 of 3 runs; with the exception in the description, 5 of 5 | `skills/branch-before-you-commit/evals/scenarios.md` |
| Two skills answered one request (a unique email): the database constraint was added and the capitals were missed, 4 of 15 | `docs/full-install.md` |
| A review check matched "rate limit" as "the list has no limit" and hid a real gain | `skills/omniforge/evals/scenarios.md` |
| A design check read the installed skill's own files as part of the design, and later passed a 50-word answer with one approach | `skills/design-before-you-build/evals/scenarios.md` |
| A purge check missed backups kept outside the project, a place the skill allows | `docs/full-install.md` |

**Not tested:** whether an agent that reads this checklist writes better skills than one that does not.
