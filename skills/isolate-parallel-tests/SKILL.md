---
name: isolate-parallel-tests
description: Use when making tests run on several workers, processes or CI jobs at once against one database server - a parallel test runner, pytest-xdist, Vitest or Jest workers, a script that splits the test files. Requires a database per worker, created by the run and dropped at the end even when a test fails, and fixing any query that reads the whole server (pg_locks, pg_stat_activity, a list of databases) to look only at its own database instead of running its tests alone.
metadata:
  tier: measured
---

# Isolate parallel tests

Tests written for one process share more than rows: they share the server.

**Why:** with a database per worker the suite goes green, and two things still go wrong. The
databases stay on the server after the run, so the next run starts from someone's leftovers.
And a test that asks the server a question ("how many locks are held?") now sees the other
workers and fails one run in a few. The usual patch, running that test alone at the end, hides
it and gives back the time the workers gained.

## Steps

1. **One database per worker**, named after the run and the worker (`app_test_<pid>_<n>`), so
   two runs on one server cannot collide. Build the schema once and copy it
   (`CREATE DATABASE x TEMPLATE t` in PostgreSQL) or load it per worker.
2. **Point each worker at its database through the settings the tests already read** (an
   environment variable such as `PGDATABASE`). Do not edit the tests to do it.
3. **Drop every database you created in a `finally` or a `trap`**: after a green run, a red
   one and an interrupted one. Then list the server's databases and check none of yours is left.
4. **Search for reads of the whole server** in the tests and in the code they call: `pg_locks`,
   `pg_stat_activity`, `pg_database`, a count of connections. They see every worker.
   **Fix the query** so it looks at its own database
   (`WHERE database = (SELECT oid FROM pg_database WHERE datname = current_database())` for
   `pg_locks`, `WHERE datname = current_database()` for `pg_stat_activity`). If the query is
   in the app, that is a bug in the app: fix it there and say so.
5. **Do not move those tests to run alone.** It passes, and it stops being true on a server
   anyone else uses.
6. **Run the whole suite five times and time it against one worker.** Report both numbers,
   and how many tests ran: a parallel runner that silently skips a file is also faster.

| Thought | Answer |
|---|---|
| "It is green on four workers" | Run it five times, then look at what is left on the server. |
| "I will run the flaky file by itself" | That is the workaround. The query is wrong: fix the query. |
| "Fixed database names are simpler" | Until a run dies halfway and the next one finds them. |

## When not to use

- Tests that share nothing outside their process: no database server, no shared folder.
- One worker. Parallelism was not asked for.
- A suite that is slow for reasons inside the tests (sleeps, slow hashes): fix those first,
  the gain is larger (`build-a-fast-pipeline`).
