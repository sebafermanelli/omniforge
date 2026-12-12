---
name: build-accounts-safely
description: Use when writing sign-up, login, password reset, email change or any flow that proves who a user is with a secret or a link - passwords, reset tokens, magic links, invitations, sessions. A checklist for how those secrets are created, stored, used once and expired.
metadata:
  tier: reference
---

# Build accounts safely

Reference checklist. The models we tested followed it unprompted
([results](evals/scenarios.md)); it is here for other models and for people. Each line
names its check or source ([sources](references/sources.md)).

If a maintained library or provider already does this in the project, use it. Write these
flows by hand only when there is none.

## Passwords

- **Hash with an algorithm made for passwords** (Argon2id, scrypt, bcrypt), with a salt
  per user. A plain SHA-256 is not one: two users with one password must not share a hash.
- **Compare in constant time** and answer the same for "no such user" and "wrong password".

## Tokens: reset links, invitations, magic links

- **Unguessable**: from the system's secure generator (`secrets` in Python,
  `crypto.randomBytes` in Node), 128 bits or more. Never a counter, a timestamp or `random`.
- **Stored as a hash** (SHA-256 of the token is enough: it is already random, and it must be
  found by lookup). A leaked database must not hand out working links.
- **Works once.** Mark it used in the same statement that checks it.
- **Expires**, and soon: the expiry is checked on use, not only written.
- **A new request kills the older tokens** for that account.
- **Tied to one account.** Using it changes nothing for anyone else.

## The flow around them

- **Do not reveal which emails have accounts** in what the caller sees.
- **One person, one account**: see `normalize-identifiers`.
- **After a password change, end the other sessions** and tell the user by email.
- **Limit attempts** on login and on reset requests.
- **Never log** passwords, tokens or the request body that carries them. Log who tried and
  the outcome.
- **A data export lists its fields by name.** `SELECT *` on the users table sends the
  password hash to the customer.

## When not to use

- The project uses an identity provider or an auth library for this flow.
