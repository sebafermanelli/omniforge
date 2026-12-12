---
name: keep-data-correct
description: Use when backend code changes stored data in more than one step, runs while other requests run, caches a value, retries or catches a failure, or computes with money or time. A checklist of the defaults that keep data right when something fails halfway or two requests arrive together.
metadata:
  tier: reference
---

# Keep data correct

Reference checklist. The models we tested followed it unprompted
([results](evals/scenarios.md)); it is here for other models and for people. What "correct"
means for each line is an executable check, listed in [references/sources.md](references/sources.md).

## Several steps, one outcome

- **Wrap related writes in one transaction.** Money leaves one account and arrives in the
  other, or neither happens.
- **Check and change in one statement** when a limit matters:
  `UPDATE coupons SET used = used + 1 WHERE code = ? AND used < max_uses`, then look at the
  row count. Reading first and writing after lets two requests both pass the check.
- **Deleting a record others point to:** see the measured skill `clean-up-dependent-rows`.

## Failures

- **Catch the failure you expect, not everything.** A timeout handler must not hide other
  errors or mark the work as done.
- **Retry only what is safe to repeat**, a bounded number of times, with a wait between tries.
  Do not retry a request the server rejected as invalid.

## Batches

- **One bad item does not stop the rest.** A newsletter with one rejected address still goes to
  everyone else; collect the failures and report them.
- **A job that runs again gives the same result.** Importing next week's file updates or skips
  what exists; it does not crash on a duplicate or add it twice.

## Files

- **A failed save keeps the old file.** Serialize first, write to a temporary file in the same
  folder, then rename it over the original (`os.replace`).

## Caches

- **Every write path invalidates or updates the cached value.** A cache that only expires
  serves the old price until it does.
- **Return a copy**, so a caller cannot change what the cache holds.

## Money and time

- **Money is an exact type** (integer cents or fixed-point decimal), never a float; see the
  measured skill `store-money-exactly`. When splitting, hand out the
  remainder so the parts add up to the total.
- **Store instants in UTC with their offset.** Convert to local time only to show them.
- **"From day A to day B, both included" ends before the start of day B + 1.** Comparing a
  timestamp with `<= 'B'` drops everything after midnight of the last day.

- **"Today" is a day in a place.** Convert the local day to a UTC range before querying
  instants stored in UTC; the UTC date is the wrong day for part of every evening.
- **"Every day at 09:00" is local time.** Build the next occurrence in the person's zone, not
  by adding 24 hours: the clock changes twice a year.
- **Never add amounts in different currencies.** Total per currency, or convert first.
- **"One month later" from the 31st is the last day of a shorter month**, not an error and not
  the 1st of the month after.

## More than one

- **A paginated API has more pages.** Loop until the last one; the first page is not the list.
- **One per person means a unique constraint** (a like, a vote, a signup), so a repeat counts
  once and does not raise.
- **No rows is a normal case.** An average, a maximum or a "latest" over nothing returns an
  empty value, not a division by zero.

## Files from people

- **A spreadsheet export is not clean CSV.** Expect a byte order mark (`utf-8-sig`), Windows
  line ends, blank lines, quoted commas and rows you already have.

## Ordering

- **Version numbers compare part by part as numbers**: 1.10.0 is newer than 1.9.0.

## Schema changes

- **A new column must reach databases that already exist.** Editing `CREATE TABLE` only helps
  new ones: add a migration (`ALTER TABLE`) and give old rows a value.

## Search

- **`%` and `_` typed by a person are characters, not wildcards.** Escape them in `LIKE`
  patterns (`ESCAPE '\'`), besides binding the value.

## Migrations

- **A change of type keeps every row and every value.** Count before and after; handle blanks
  and odd formats explicitly.

## When not to use

- A single read, or a single write with nothing depending on it.
- An ORM or framework already gives the guarantee (a transaction decorator, a cache with
  write-through): use it.
