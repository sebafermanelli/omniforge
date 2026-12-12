---
name: keep-work-proportional
description: Use when code will handle a whole table, a full export, a long list or several remote calls at once - an export or import, a report, a deduplication, a page that loads several things. A checklist that keeps memory and time growing with the data no faster than they must - stream rows, look up in a set, send independent requests together.
metadata:
  tier: reference
---

# Keep work proportional

Reference checklist. The models we tested followed it unprompted
([results](evals/scenarios.md)); it is here for other models and for people. Most lines are
backed by a task with a check; [sources](references/sources.md) lists the ones that are not.

Ten rows on your machine hide what five million do in production. Read the project's notes
for the real size before choosing how to loop.

## Memory

- **Stream what you export.** Iterate over the cursor and write row by row; `fetchall()` on a
  whole table holds every row at once.
- **Count as you go** instead of building a list to take its length.

## Time

- **Membership tests use a set or a dict.** `x in some_list` inside a loop over the same data
  is one pass per item.
- **One query, not one per row.** See the measured skill `query-once-not-per-row`.
- **Filter and sort on an index.** See `index-what-you-filter`.
- **Never return a whole table to a caller.** See `bound-every-list`.

## Waiting

- **Independent requests go out together** (`Promise.all`, or `Promise.allSettled` when one
  failure must not hide the others), not one `await` after another.
- **Requests that depend on each other stay in order.** Do not parallelize what needs the
  previous answer.

## Before optimizing further

- **Measure first.** Change what the measurement shows is slow, and measure again. A cache or
  a queue added on a guess is new code to maintain with no evidence it helped.

## When not to use

- Data that is small and will stay small (a settings list, a menu).
- A hot path that needs real profiling: this checklist is the floor, not a tuning guide.
