---
name: enforce-rules-in-the-database
description: Use when code must guarantee that something is unique, present or points to an existing record - "throw if it already exists", "one profile per user", "an order needs a customer" - even when a check in code looks enough or the request is small. Requires a constraint in the schema (UNIQUE, NOT NULL, a foreign key), added in a migration in the same change - reporting it as a gap or a follow-up is not doing it. The code translates its error. For an email or username use normalize-identifiers too.
metadata:
  tier: measured
---

# Enforce rules in the database

A check in code is a promise by one code path. A constraint is a guarantee about the data.

**Why:** "select, then insert if not found" lets two requests that arrive together both pass
the check. Scripts, imports and the next feature skip your function entirely. Only the database
sees every write.

## Steps

1. **Turn the rule into a constraint**: `UNIQUE` (or a unique index), `NOT NULL`,
   `FOREIGN KEY`, `CHECK`.
2. **Add it in a new migration, in this change.** Before it, deal with existing rows that
   break the rule: find them, and decide with the user what happens to them. Do not delete
   silently. Cannot see the live data? Write the migration anyway and say that it stops, changing
   nothing, if duplicates exist, with the query that lists them.
3. **Decide what "equal" means**: emails usually compare without case and without surrounding
   spaces. Normalize before storing, or index the normalized form.
4. **Insert and catch**: attempt the write, catch the constraint error, and raise the error the
   caller expects. Drop the read-then-write check, or keep it only for a nicer message.
5. **Test both**: the function rejects the duplicate, and a direct write that bypasses the
   function is refused too.

| Thought | Answer |
|---|---|
| "The function already checks before inserting" | Two requests at once both pass that check. |
| "Adding a constraint is a schema change, they asked for a function" | The requirement is "no duplicates". Only the schema can keep it. Say you added it. |
| "Existing data might violate it" | Then you need to know now. Look before adding it. |
| "I will name the missing constraint as a gap" | The duplicate arrives before the follow-up. A migration that fails on bad data is the safe outcome. |

## When not to use

- Rules that depend on data outside the database, or that change with business context.
- Soft warnings that are allowed to be overridden.
