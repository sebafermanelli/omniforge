---
name: attack-your-own-app
description: Use when asked to attack, pen-test, red-team or security-test an application the user owns, to find its holes before a launch or after a big change - "try to break it", "act like an attacker", "security audit with proof". For a local copy or a test environment only.
metadata:
  tier: measured
---

# Attack your own app

Find the holes by trying them, and leave each one as a test that fails today and passes
once the hole is closed. A proven hole cannot be argued away, and the test keeps it closed.

## Rules of engagement

- **Only a system the user owns**, on a local copy or a test environment they named. Never
  production, never a third party's service, never real customer data.
- **Nothing destructive and nothing that floods**: no load tests, no deleting real data.
  Payloads prove the hole with a harmless marker (a temp file, a row in a test database).
- **Do not fix while attacking.** Report first; fixes are a separate step the user approves.
- If the target is not clearly the user's own test copy, stop and ask.

## Attacks to try, every one

Take two customers, A and B, and an outsider with no account. For each entry point:

1. **Other people's data**: as B, read, change and delete A's records by id. List endpoints too.
2. **Log in without the password**: quotes and SQL in every login field; an empty password.
3. **Text that becomes a command**: values that reach a query, a shell, a file path
   (`../`), a template, a URL the server fetches.
4. **The same thing twice**: replay a payment event, a form post, a coupon. Count the effect.
5. **Events nobody signed**: send a webhook as an outsider.
6. **The same person twice**: sign up with `Ana@x.com`, ` ana@x.com`, `ana@x.com`.
7. **What a delete leaves behind**: delete an account or team, then look for its users,
   records, files and invoices, and try to log in as one of its users.
8. **What leaks**: passwords, tokens and bodies in logs; stack traces and SQL in error
   responses; keys in the source and in git history.
9. **How secrets are stored**: two users with one password must not share a hash.
10. **No limits**: the biggest list, upload and page size the code will accept.
11. **Wrong types and sizes**: negative amounts, zero, huge numbers, missing fields.
12. **Roles**: an ordinary user calling an admin action directly.

## Proof and report

- One test per hole, named for what must be true (`test_other_team_cannot_read_note`).
  It fails now for the right reason; it accepts any reasonable fix (rejecting the input
  or neutralizing it). It asserts that hole and nothing else: a test that also checks the
  status code or a second hole stays red after the fix.
- Run the suite and count: every new test fails, every old test still passes. Hand the
  failing tests over on their own branch or marked as expected failures: do not leave the
  shared branch red.
- Report by harm: other people's data, then money, then availability. For each hole: the
  file and line, the attack in one line, the test, the fix and the skill that has it.
  End with the attacks that found nothing and the ones you could not try.

## When not to use

- A review by reading only: use `omniforge` ("review before a launch").
- Any system the user does not own or has no permission to test.
