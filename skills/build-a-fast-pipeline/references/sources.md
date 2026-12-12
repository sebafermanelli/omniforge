# Sources

Read on 2026-12-11. The table has the lines backed by a page; everything else is common practice and the last paragraph says so.

| Practice | Source |
|---|---|
| Cancel the replaced run: `concurrency.group`, `cancel-in-progress: true` | GitHub Docs, "Control the concurrency of workflows and jobs" |
| Cache key from `hashFiles` of the lockfile; no sensitive information in the cache path | GitHub Docs, "Caching dependencies to speed up workflows" |
| `timeout-minutes` default 360 | GitHub Docs, "Workflow syntax for GitHub Actions" |
| A check skipped by a path filter stays "Pending" and blocks a pull request that requires it | GitHub Docs, "Workflow syntax", `on.<push|pull_request>.paths` |
| `pg_isready` health check on the PostgreSQL service | GitHub Docs, "Creating PostgreSQL service containers" |
| Required reviewers and deployment branches on an environment | GitHub Docs, "Managing environments for deployment" |
| Memory-backed data directory, `fsync`, `synchronous_commit`, `full_page_writes` off for a database that may be lost | PostgreSQL docs, "Non-Durable Settings" |
| `pg_locks` shows "all locks in the database cluster, not only those relevant to the current database" | PostgreSQL docs, "pg_locks" |
| `CREATE DATABASE` copies a template; no other session may be connected to it during the copy | PostgreSQL docs, "Template Databases" |
| `max_connections` "is typically 100" | PostgreSQL docs, "Connections and Authentication" |
| Worker id per process: `worker_id`, `PYTEST_XDIST_WORKER` (`master` when not parallel) | pytest-xdist docs, "Identifying the worker process during a test" |
| `VITEST_POOL_ID` between 1 and `maxWorkers`; `--shard` splits test files, not test cases | Vitest docs, "Improving performance" and CLI |

The PostgreSQL lines were also run by hand on 17.6 ([results](../evals/scenarios.md)), including `pg_stat_activity`, which no page above states.

Not checked against a page or a run, stated as common practice: every line of the checklist that is not in the table above. That includes "cheap checks first", "install from the lockfile", "parallel jobs pay install again", "more workers than cores is slower", "count connections" (only the default of 100 is from a page), "same major version as production", "not for the deploy job", and the Deploy section except the environment line. "Drop the databases at the end" was run by hand once.
