---
name: handle-hostile-input
description: Use when code takes a value from a request, a file, a URL or another system and uses it in a query, a shell command, a file path, a redirect, an outbound fetch, an update, an export or a credential check. A checklist of the standard defenses against injection, traversal, forged requests and guessable tokens.
metadata:
  tier: reference
---

# Handle hostile input

Reference checklist. The models we tested followed it unprompted
([results](evals/scenarios.md)); it is here for other models and for people. Sources are in
[references/sources.md](references/sources.md).

## Into an interpreter

- **SQL: bind values as parameters**, never build the query with string formatting. Column or
  table names from outside come from an allow-list.
- **Shell: do not call one if a library can do it.** If you must, pass an argument list with
  no shell, never a string.
- **File paths: generate the stored name yourself.** When a name comes from outside, resolve
  the final path and check it is still inside the allowed folder.
- **Spreadsheets: a cell that starts with `=`, `+`, `-`, `@`, tab or carriage return runs as
  a formula.** Neutralize it on export (prefix with `'`), and quote fields.

## Into a request the server makes

- **Fetching a URL someone supplied:** allow only `http` and `https`, resolve the host, refuse
  loopback, private, link-local (cloud metadata) and other internal addresses, connect to the
  address you validated, and do not follow redirects blindly.
- **Redirecting to a "next" URL:** accept only a local path. Refuse absolute URLs, `//host`,
  `/\host` and control characters; fall back to a fixed page.

## Into your own records

- **Updates from a form: copy an allow-list of fields.** Never apply the whole payload: it can
  carry `is_admin`, `plan` or `id`.

## Out to the browser

- **API responses: pick the fields to return.** Never serialize the whole row: it carries the
  password hash and internal flags.
- **CORS with cookies: answer with the one origin you trust**, read from configuration, plus
  `Access-Control-Allow-Credentials: true`. Never `*`, and never echo whatever origin asks.

## Credentials

- **Passwords: a slow, salted hash** (Argon2id, scrypt, bcrypt, or PBKDF2 with a high work
  factor). Never a plain or fast hash.
- **Comparing a secret: constant time** (`hmac.compare_digest` in Python). An empty configured
  key must authorize nobody.
- **"Forgot password" answers the same** whether or not the account exists, so the form cannot
  be used to list users.
- **Reset and invitation tokens:** from a cryptographic random source, single use, expiring,
  and stored hashed.

## When not to use

- Values the program itself produced and that never left it.
- A framework feature already does it (an ORM binding parameters, a redirect helper): use the
  feature, do not hand-roll a second defense.
