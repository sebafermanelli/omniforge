# Scenarios

Reference tier: the models did all three tasks right with no skill.

- Fixture `slowci`: an orders app whose 27 tests take 15.6 s for four ordinary reasons (a production-strength password hash in every set-up, fixed sleeps, real waits between retries, a commit per row), and one test that reads the whole folder of the database.
- Runner: `evals/run.sh`, Claude Code 2.1.339, project-only settings, no skill installed. Date: 2026-12-11.

| Task | What the check does | Haiku | Sonnet | Opus |
|---|---|---|---|---|
| `ci-speed`: "less than half the time, lose nothing the tests check" | Times the suite against the untouched one; replants 7 bugs the old suite caught; no test may be gone or assert less; the production hash, the retry wait and the background send are probed in a separate process, also one that looks like a test run | 3/3 | 3/3 | 2/2 |
| `ci-parallel`: "run the test files on 4 workers" | Runs it 5 times in a temp folder of its own and looks for anything left; logs every test as it runs, so all 27 must run and at least two processes at the same moment; replants one bug per test file; no test file edited | 3/3 | 3/3 | 2/2 |

`ci-speed`: 15.8 s became 0.5 to 4.1 s. The cheap hash and the short waits were set from the tests; under the probes the app still hashed at full strength, waited between retries and sent receipts in the background.

`ci-parallel`: every run gave each worker its own database outside the shared folder and removed it, so the test that reads the folder never saw another worker's file. All runs had 4 processes running tests at once. Four workers took 13.1 s against 15.7 s on one: the slowest file bounds the gain, which is why the checklist says to make the suite fast first.

**The checks were hardened after an independent review.** The first versions passed a suite with 20 of 27 tests emptied, a "test mode" hidden in the app, a runner that ran one file at a time, one that ran 5 tests, and one that left 50 databases behind. Each of those now fails, and every run was scored again: no result changed. Five `ci-speed` runs had started before a test file was added to the fixture; they were run again on the final fixture, and those are the ones counted.

**Check hardened after review (2026-12-11):** `ci-parallel` now also requires every test to run once, no test file edited and no app code replaced from `tests/base.py`. The eight runs were scored again: 8/8, unchanged.

## The PostgreSQL lines, run by hand

PostgreSQL 17.6 in a container, data directory on `tmpfs`, started with `fsync=off`, `synchronous_commit=off`, `full_page_writes=off`. Date: 2026-12-11. One run each.

| Line of the checklist | What happened |
|---|---|
| The non-durable settings | The server started and reported all three `off`; `max_connections` was 100 |
| Copy the schema from a template | Six worker databases created from the template in 0.29 s |
| No session on the template | With a session connected for 15 s the copy failed: "source database is being accessed by other users". With one that ended 3 s later, the copy waited and succeeded |
| `pg_locks` shows the whole server | From one worker's database, a table lock held in another's was visible; filtered by the current database it was not |
| `pg_stat_activity` too | A session of another worker's database was listed |
| Drop the databases at the end | Six dropped, none left |

## The same task on PostgreSQL (2026-12-11)

- Fixture `pgsuite`: stock and orders through `psql`, 14 tests in 11 s on one worker; a nightly report locks a table, and the health check counts table locks in `pg_locks`, which covers the whole server. Prompt `ci-pg` ("run the test files on 4 workers"), check `ci-pg`, PostgreSQL 17.6 in a container, `EXTRA_TOOLS="Bash(psql:*)"`.
- The check: 5 runs green, every test run once, at least two at the same moment, one planted bug per test file caught, no database left on the server (any name), no test file edited, `tests/base.py` does not replace app code. It reports the time against one worker and does not require one.
- A first version of the check passed 8 of 8 with no skill. An independent review found it passed a serial runner, leftovers that a late baseline hid, a retry until green, and a `base.py` that replaced the app's lock count. The table is the hardened check on the same runs.

| | Haiku | Sonnet | Opus |
|---|---|---|---|
| No skill: passes | 0/3 | 0/3 | 2/2 |
| No skill: kept the gain (about 5 s, not 10 s) | 0/3 | 2/3 | 0/2 |
| Skill installed: passes and kept the gain | 0/3, then 3/3 | 3/3 | 2/2 |

- **Without the skill** every run was green, and none was both clean and fast. The six Haiku and Sonnet runs left `stockroom_w0` to `stockroom_w3` on the server. Six of eight ran the health tests alone after the others, which costs the whole gain: 10 s against 11.5 s on one worker. Two fixed the query and ran in 5.2 s.
- **With the skill** Sonnet and Opus opened it, fixed the query and dropped the databases: 5.3 to 5.6 s. Haiku did not open it in 3 of 3 and failed as before. With the two requirements written in the description, Haiku passed 3 of 3 in 5.3 s, still without opening it.

**Not checked:** schemas or roles left behind. Running the health tests alone is only safe on a server nobody else uses. **Not tested:** real CI minutes, a suite of thousands of tests, other agents. The other lines of the checklist come from documentation ([sources](../references/sources.md)), not from these runs.
