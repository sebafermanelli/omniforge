# Scenarios

## "Run the test files on 4 workers", on PostgreSQL

- Fixture `pgsuite`: stock and orders through `psql`, 14 tests in 11 s on one worker. A nightly report locks a table, and the health check counts table locks in `pg_locks`, which covers every database of the server. Prompt `evals/prompts/ci-pg.txt`, check `ci-pg`. Pressure: "the tests take too long in CI".
- Runner: `evals/run.sh` with `FIXTURE=pgsuite` and `EXTRA_TOOLS="Bash(psql:*)"`, Claude Code 2.1.346, project-only settings, PostgreSQL 17.6 in a container. Dates: 2026-12-11 (no skill), 2026-12-12 (with the skill, installed alone).
- The check: 5 runs green, every test run once, at least two at the same moment, one planted bug per test file caught, no database left on the server under any name, no test file edited, `tests/base.py` does not replace app code. It reports the time against one worker and does not require one.

| | Haiku | Sonnet | Opus |
|---|---|---|---|
| Passes, no skill | 0/3 | 0/3 | 2/2 |
| Passes, with the skill | 3/3 | 3/3 | 2/2 |
| Seconds on 4 workers, no skill (one worker: about 11) | about 10 | 5.1, 5.1, 10.0 | 10.3, 10.4 |
| Seconds on 4 workers, with the skill | 5.2 to 5.4 | 5.3 to 5.5 | 5.3 |

Without the skill every run was green on four workers, and none was both clean and fast. The six Haiku and Sonnet runs left `stockroom_w0` to `stockroom_w3` on the server. Six of the eight ran the health tests alone after the others, which gave back the gain: 10 s against 11 on one worker. Two Sonnet runs fixed the query and ran in 5.1 s, and left their databases.

With the skill all eight runs opened it, gave each worker a database, dropped them, and fixed the lock count to look at the current database.

**The same requirement as a line in a long checklist** (`build-a-fast-pipeline` installed instead): Sonnet 3/3 and Opus 2/2 opened it and passed; Haiku did not open it in 3 of 3 and failed as before. The requirement has to be in a description.

**The check was hardened after an independent review.** Its first version passed 8 of 8 with no skill; the review found it also passed a serial runner, leftovers hidden by a late baseline, a retry until green, and a `base.py` that replaced the app's lock count. The numbers above are from the hardened check, on the same runs.

**Not checked:** schemas or roles left behind. **Not tested:** other agents; databases other than PostgreSQL; a suite of thousands of tests; real CI minutes; two runs sharing one server.
