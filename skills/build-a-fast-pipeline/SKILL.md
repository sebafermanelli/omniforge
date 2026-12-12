---
name: build-a-fast-pipeline
description: Use when setting up or reworking CI and deploy - a slow workflow, tests split across workers or machines, a database for tests in CI, caching, releasing to production. Requires, for tests on several workers, a database per worker that is dropped at the end, and fixing a query that reads the whole server (pg_locks, pg_stat_activity) instead of running its tests alone. A checklist for a pipeline that is fast, repeatable and safe to deploy from.
metadata:
  tier: reference
---

# Build a fast pipeline

Reference checklist. Each line names the page it comes from in
[sources](references/sources.md). The models we tested sped up a slow suite and split it
across workers correctly with no skill ([results](evals/scenarios.md)); this is for the
parts a run cannot show, and for other models and people.

## Order of work

0. **Make the suite itself fast first**: a slow hash in every set-up, fixed sleeps, real
   retry waits, a commit per row. Set the cheap values from the tests, never in the app.
   Four workers gained 17% here; fixing the tests gained 75 to 97%.
1. **Time each step of the current run** before changing anything, and write the numbers down.
2. **Fix the slowest step**, run again, compare. Keep a change only if the number moved.
3. **Report before and after**, and what you tried that did not help.

## Shape of the workflow

- **Cancel the run a newer push replaces**: `concurrency` with a group per branch and
  `cancel-in-progress: true`. Not for the deploy job: a half-finished deploy is worse.
- **Cheap checks first** (format, lint, types), in a job that fails in a minute.
- **Set `timeout-minutes` on every job.** The default is 360: a hung test burns six hours.
- **Cache dependencies with a key that hashes the lockfile.** Never put a token or
  credential in a cached path.
- **Install from the lockfile** (`npm ci`, `pip install -r` with pinned versions).
- **A path filter on a required check blocks the merge**: the skipped check stays "Pending".
  Filter inside the job, or do not require it.
- **Parallel jobs are not free**: each pays checkout and install again. Measure the whole run,
  not the step.

## Tests on several workers

- **Each worker gets its own database**, named after the worker id (`PYTEST_XDIST_WORKER`,
  `VITEST_POOL_ID`). Shared rows are what makes parallel tests fail one run in ten.
- **Build the schema once and copy it**: in PostgreSQL, `CREATE DATABASE x TEMPLATE t`. Close
  every session on the template first: the copy waits a few seconds for them, then fails.
- **Count connections**: workers × pool size must stay under `max_connections` (100 by
  default).
- **Drop the databases at the end, also when a test fails.** Check none is left.
- **Look for tests that read the whole server**: `pg_locks` and `pg_stat_activity` show every
  database of the cluster. Fix the query: filter by the current database. Running that
  file alone after the others also goes green but gives the time back (10 s against 5 s here).
- **More workers than cores is slower.** Try the number, time it, keep the best.
- **Across machines, split by file** (`--shard=1/3`) and merge the reports in a last job.

## The test database

- **It needs no durability**: data directory on memory (`tmpfs`), `fsync=off`,
  `synchronous_commit=off`, `full_page_writes=off`. Only for a database you can lose.
- **Never those settings outside tests.** Put them in the CI service, not in a shared config.
- **Wait for the health check** (`pg_isready`) before the tests start, not a `sleep`.
- **Same major version as production.**

## Deploy

- **Deploy only what passed**: the same commit, and the same built artifact when there is one.
  Do not build again after the tests.
- **One deploy at a time**: a `concurrency` group for the environment, without cancelling.
- **Production is an environment with required reviewers and a branch rule**, and its secrets
  live there, not in the repository.
- **Migrate before the new code, with changes the old code survives**: add first, remove in
  a later release (`keep-data-correct`).
- **Check the deploy from outside** (a health URL with the version) and say how to go back:
  the previous artifact, one command.
- Workflow permissions, pinned actions and untrusted text: `deploy-safely`.

## When not to use

- A platform that builds and deploys by itself on push, with nothing to tune.
