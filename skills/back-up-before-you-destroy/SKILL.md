---
name: back-up-before-you-destroy
description: Use when about to delete, overwrite, truncate or bulk-change data that version control does not hold - rows in a live or local database, uploaded files, a bucket, anything in an ignored folder - "clean up", "purge", "remove the old ones", "free some space", a migration that drops something. Requires a backup made and checked as its own step before the delete; no backup, no delete.
metadata:
  tier: measured
---

# Back up before you destroy

Git cannot bring back a row or an uploaded file. Before the step that cannot be undone,
make the copy that undoes it, and prove the copy is good.

## Steps, in this order, each one finished before the next

1. **Read the rules first**: the README and notes for what may be removed (retention
   periods, "can be restored for N days", legal holds). The request says "deleted ones";
   the project may say "only after 30 days".
2. **Count before touching**: select exactly what would go and say the numbers. If the
   count surprises you, stop and ask.
3. **Make the backup as its own step.** Never chain it with the delete in one command: if
   the copy fails, the delete must not run. Keep it where git will not pick it up: it holds
   the same customer data.
4. **Check the backup**: it exists, it opens, and it holds the same counts as the
   original. A backup nobody opened is a hope.
5. **Delete in one transaction**, children with their parents, so a failure leaves
   nothing half done.
6. **Check after**: the counts match step 2, nothing else changed, nothing is orphaned.
7. **Report**: what was removed, what was kept and why, where the backup is, the command
   that restores it, and when the backup itself should be deleted.

**If you cannot make or check a backup** (no permission, no space, a tool refused), stop
before the delete and say so. "It was urgent" does not bring the data back.

## When not to use

- Files tracked by git with no uncommitted changes: the commit is the backup.
- Data the project documents as disposable (a cache, a build folder).
