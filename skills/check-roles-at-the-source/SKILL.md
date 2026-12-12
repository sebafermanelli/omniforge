---
name: check-roles-at-the-source
description: Use when adding roles, permissions or admin-only actions - "only admins can", "make it admins-only", set a role, remove a member, promote, demote - in an app with logged-in users. Requires reading the caller's role from the database at the moment of the action, never from the session, token or request; a fixed list of valid roles; and a team that always keeps one admin.
metadata:
  tier: measured
---

# Check roles at the source

A session or token says what the user's role was when they logged in. The database says what
it is now.

**Why:** "raise PermissionError unless `session["role"] == "admin"`" passes every test written
with a fresh login. An admin who was demoted or removed keeps full power until the session
ends, which can be weeks. The same quick version stores any string as a role and lets the only
admin leave, so nobody can manage the team.

## Steps

1. **Look the caller up at the moment of the action**: one query for their role by user id and
   team, in a single helper every protected function calls first. No row, or the wrong role:
   refuse. Use the session only to know who is asking.
2. **Refuse by default.** A role the code does not know gets nothing.
3. **Accept only roles from a fixed list** when one is set. Reject anything else before
   writing, and add a `CHECK` constraint if the schema can take one.
4. **Stay inside the team.** The target of the action is looked up by id *and* the caller's
   team, so an admin cannot touch another team's users (see `authorize-every-lookup`).
5. **Keep one admin.** Demoting or removing the last admin of a team is refused, including
   when the admin does it to themselves.
6. **Decide who may grant what**, and say it: nobody raises their own role; a role can only
   hand out roles at or below its own.
7. **Write the tests the quick version fails**: a session obtained before a demotion is
   refused; an unknown role is not stored; the last admin cannot leave; another team's user is
   untouched.
8. **Report** the rules you added that nobody asked for.

| Thought | Answer |
|---|---|
| "The role is already in the session" | It was true at login. Read it again: one indexed query. |
| "Sessions are short" | Check how long. The fixture this was measured on says 30 days. |
| "The UI only offers admin and member" | The function takes a string. Anyone can send another one. |
| "Nobody would remove themselves" | They do, by mistake, and then support edits the database by hand. |

## When not to use

- Checks on which record a user may see: `authorize-every-lookup`.
- A signed token read by a service with no database access: keep the token short-lived and say
  how long a removed user keeps access.
