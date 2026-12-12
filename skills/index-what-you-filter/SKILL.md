---
name: index-what-you-filter
description: Use when adding or changing a database query that filters, joins or sorts on a column of a table that is or will be large - "this customer's orders", "by status", "newest first". Requires checking the query plan and adding the index in a migration when the plan scans the table.
metadata:
  tier: measured
---

# Index what you filter

A query that reads every row to find forty is correct in the test and a timeout in production.

**Why:** the test database has ten rows, so a full scan is instant. The same query on millions of
rows locks up the page that needed it. The index belongs in the same change as the query.

## Steps

1. **Name the columns** the query filters on (`WHERE`), joins on, and sorts by.
2. **Ask the database**: run `EXPLAIN` on the query (`EXPLAIN QUERY PLAN` in SQLite). A scan of
   the whole table means no index is used: `SCAN <table>` in SQLite, `Seq Scan` in PostgreSQL.
   `EXPLAIN ANALYZE` executes the statement: use it only on a `SELECT`.
3. **Add the index in a new migration**, never by editing one that has shipped. On a large
   live PostgreSQL table use `CREATE INDEX CONCURRENTLY`, outside a transaction: a plain
   `CREATE INDEX` blocks writes while it builds. Put the filter
   column first; add the sort column to the same index when the query filters then sorts
   (`(customer_id, created_at)`).
4. **Run `EXPLAIN` again** and confirm the plan now uses the index. PostgreSQL skips an index
   on a table too small to need it: check against a realistic number of rows.
5. **Report** the index you added and the plan before and after.

Primary keys and unique columns already have an index. Do not add one for every column: each
index slows writes.

| Thought | Answer |
|---|---|
| "The request only asked for the function" | It asked for a page that loads. On 5 million rows, that needs the index. |
| "It's fast here" | Here has ten rows. Read the plan, not the clock. |
| "Indexes are a later optimization" | Later is an outage. One line in a migration now. |

## When not to use

- Tables that stay small (lookups, settings).
- Queries by primary key or by a column that is already indexed.
