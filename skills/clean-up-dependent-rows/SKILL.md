---
name: clean-up-dependent-rows
description: Use when writing code that deletes a record other records point to - delete a user, an account, a project, a customer, a category - or adding any "remove" function. Requires finding every table that references the record and, in the same transaction, deleting those rows, detaching them, or refusing the delete; never leaving rows that point at nothing; and saying which was chosen.
metadata:
  tier: measured
---

# Clean up dependent rows

"Remove the account" is one `DELETE` only if nothing else mentions the account.

**Why:** the rows left behind still carry the old id. Reports count orders of a customer who
does not exist, a join silently drops them, personal data survives a deletion the user asked
for, and a later record that reuses the id inherits them. Nothing fails, so nobody notices.

## Steps

1. **Find every reference.** Search the schema and the code for the record's id column
   (`user_id`, `owner_id`, `account_id`) in other tables. Do not trust foreign keys to tell
   you: many schemas do not declare them, and SQLite ignores them unless
   `PRAGMA foreign_keys = ON` is set on each connection.
2. **Decide per table**, by what the rows are:

   | The rows are | Do |
   |---|---|
   | Part of the record (sessions, settings, tokens) | Delete them |
   | History that must stay (orders, payments, audit) | Keep them, detach or anonymize the reference, or refuse the delete |
   | Shared with others (a team's documents) | Reassign, or refuse |

3. **Do it in one transaction** with the delete itself: all of it happens or none.
4. **Keep counters right.** If another table counts those rows, decide whether it changes.
5. **Say what you chose** in your answer, table by table, and what you left as a decision
   for the person. Silence is the failure; a stated choice can be corrected.
6. **Test it**: delete a record that has dependents and assert nothing points at it.

| Thought | Answer |
|---|---|
| "There is no foreign key, so nothing depends on it" | A missing constraint means nobody is checking, not that nothing points there. |
| "They only asked to remove the account" | They asked for the account to be gone, not for half of it to stay. |
| "Deleting history could be wrong" | Then detach it or refuse, and say so. Do not leave it dangling. |

## When not to use

- Soft deletes that only set a flag: the rows still point at something real.
- A schema where `ON DELETE CASCADE` or `SET NULL` is declared and enforced: check that it is
  enforced, then rely on it.
