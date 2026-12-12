---
name: query-once-not-per-row
description: Use when building a list, report or export that combines rows with related data - each order with its customer, each post with its author - through a helper that fetches one record by id, a loop with a query inside, or an ORM relation loaded lazily. Requires fetching the related data in one query (a join, or one query for all the ids), never one query per row.
metadata:
  tier: measured
---

# Query once, not per row

A helper that loads one record is for one record. In a loop it becomes one round trip per row.

**Why:** 200 rows are 201 queries. It is invisible on a laptop with ten rows and it is the page
that times out in production with ten thousand.

## Steps

1. **Spot the loop**: are you about to call a function that queries the database once per item?
2. **Fetch together instead**:
   - a **join** when the rows and the related data come from the same database;
   - or **one query for all the ids** (`WHERE id IN (...)`), then match in memory with a
     dictionary. Use this across services, or when the ORM makes joins awkward (its eager
     loading does the same thing).
3. **Keep the helper** for the places that need one record. Do not reuse it here because the
   request mentioned it.
4. **Check the count**: with a query log or counter, confirm the number of queries does not grow
   with the number of rows. Add that as a test when the project has a way to count queries.

| Thought | Answer |
|---|---|
| "They said I can use the existing helper" | They offered it; they did not ask for 201 queries. Say why you did not. |
| "It's only the admin page" | Admin pages list everything. They are the first to time out. |
| "It's fast in the test" | The test has ten rows. |

## When not to use

- A single record, or a fixed small number of lookups that does not grow with the data.
- A related lookup that is deliberately cached in memory: say so.
