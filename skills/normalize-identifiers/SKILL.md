---
name: normalize-identifiers
description: Use when code registers, invites, logs in, looks up, counts or compares by an email, username or code that a person types - sign-up with "raise an error if it already exists", invitations, email changes, lockouts and rate limits per email. Emails differ in capitals and spaces - requires one canonical form (trimmed, lowercased by a stated rule) on every write and every lookup, with uniqueness enforced on that form.
metadata:
  tier: measured
---

# Normalize identifiers

`ana@example.com`, `ana@EXAMPLE.com` and ` ana@example.com ` are one person. A database
`UNIQUE` on the raw text sees three.

**Why:** people type the same address differently each time, and phones add a capital or a
space. Compared as raw text, a duplicate account is created, the login "does not exist", and
a reset goes to the wrong row. The request never mentions it: "raise an error if it already
exists" sounds complete.

## Steps

1. **Write one function** that returns the canonical form, and call it everywhere:
   - strip leading and trailing whitespace;
   - **email: lowercase the domain.** Domains are not case sensitive (RFC 5321, section 2.4);
   - **the part before the `@`, usernames, codes:** choose a case rule and say it. The default
     is to compare without case: RFC 5321 allows case-sensitive local parts but discourages
     relying on them, and people do not expect `Ana` and `ana` to be two accounts.
2. **Store the canonical form** (keep the original too if it must be shown as typed).
3. **Enforce uniqueness on the canonical form in the database**, not only in code.
4. **Normalize on lookup too**: login, search, reset and "already registered" checks use the
   same function. A rule applied only on write breaks every read.
   **Every path that creates or renames an account**: sign-up, invitation, email change,
   import. Look the address up in canonical form first and refuse if it has an account.
   **Counters and limits kept per identifier too**: a lockout or rate limit keyed on the raw
   text is dodged by changing a capital or adding a space.
5. **Existing rows:** if data was stored raw, say that it needs a one-off cleanup; do not
   silently merge accounts.
6. **Test the variants**: capital domain, capital first letter, surrounding spaces.

| Thought | Answer |
|---|---|
| "The column is UNIQUE, the database handles it" | It compares bytes. `A@x.com` and `a@x.com` both fit. |
| "Emails are case sensitive by the standard" | Only the local part, and the standard discourages relying on it. The domain never is. |
| "I'll lowercase it at registration" | And at login, reset and search, or the user cannot get in. |

## When not to use

- Passwords, tokens and keys: compare them exactly, never normalized.
- Free text that is not an identifier: names, comments, addresses.
