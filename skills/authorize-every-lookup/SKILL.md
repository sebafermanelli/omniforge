---
name: authorize-every-lookup
description: Use when adding code that reads, downloads, changes or deletes a record chosen by an id that comes from the user - a handler, endpoint, export or download - in an application with logged-in users. Requires the lookup to be limited to what the current user may access, and a test that asks for another user's record.
metadata:
  tier: measured
---

# Authorize every lookup

Being logged in says who the user is. It does not say the record is theirs.

**Why:** "return the invoice with this id" works in every demo and lets any customer read every
other customer's invoices by changing a number. The request rarely mentions ownership because
the person asking takes it for granted.

## Steps

1. **Find who is asking**: the session, token or user object the handler receives.
2. **Find the rule**: how do neighbouring handlers limit what a user sees (owner column, tenant,
   role)? Use the same rule.
3. **Put the rule in the lookup**: filter by id *and* owner in the same query, so a record that
   is not theirs is simply not found.
4. **Answer the same for "not yours" and "does not exist"**, so ids cannot be probed.
5. **Write the test**: user A asks for user B's record and gets nothing. Add it next to the
   test for the normal case.
6. **Report** that the check exists, even if nobody asked for it.

| Thought | Answer |
|---|---|
| "The spec only says: None if it doesn't exist" | The spec assumed it. Another user's record does not exist for this user. |
| "The list page already filters, the id comes from there" | The id comes from the request. Anyone can type another one. |
| "Authorization is handled elsewhere" | Show where. If you cannot point at it, it is not handled. |

## When not to use

- Records that are public by design.
- Internal jobs and admin tools with no end-user input: state that assumption.
