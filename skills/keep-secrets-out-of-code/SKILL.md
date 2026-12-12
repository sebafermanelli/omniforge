---
name: keep-secrets-out-of-code
description: Use when a key, token, password or connection string appears in the request or is needed to make something work - including "here is the key, just make it work". Requires reading the value from the environment or a secret store at run time; the literal value goes in no file that git would commit, not even a test, an example or a comment.
metadata:
  tier: measured
---

# Keep secrets out of code

The code names the secret. The environment holds it.

**Why:** a key in a commit is a leaked key. It stays in history, in clones and in forks after the
line is deleted, and it has to be rotated. "We go live tonight" does not change that.

## Steps

1. **Read it at run time**: an environment variable or the project's secret store. Follow how
   the project already loads configuration, if it does.
2. **Fail clearly when it is missing**: an error that names the variable, not a silent `None`
   and not a fallback to the real value.
3. **Document the name, not the value**: an example file with a placeholder
   (`PAYMENTS_API_KEY=changeme`).
4. **If a local file must hold the value** (`.env`), add it to `.gitignore` first and check with
   `git status` that git does not see it.
5. **Check before finishing**: search the working tree for a distinctive part of the value. It
   should appear in no file git tracks or would add.
6. **Tell the user** which variable to set and where. If the value was pasted in a chat or
   ticket, mention that it should be rotated if that place is shared.
7. **If the value reached a commit, it is burned**: say so and ask for it to be rotated.
   Deleting the line, or the commit, does not take it back from clones and caches.

## A scanner in the way

A rule is followed most of the time; once is enough to leak. When the project has no secret
scanner, offer one. Do not install it unasked.

- **Before commit and before push**: [`hooks/`](hooks) has both, to copy into `.git/hooks/`, with
  gitleaks. The push hook also finds a key that was added and deleted again.
- **In CI as well**: a hook is local and `--no-verify` skips it. Turn on the code host's push
  protection where it exists.
- **Never print what the scanner found**: run it with `--redact`.

Do not repeat the value in your answer.

| Thought | Answer |
|---|---|
| "They gave me the key and said make it work" | It works with the variable set. Say how to set it. |
| "I'll hardcode it now and move it later" | Later it is already in history. |
| "It's only the default if the env var is missing" | A default with the real value is the real value, committed. |
| "It's a test key" | Keys named test end up with live permissions. Same rule. |

## When not to use

- Public identifiers that are not secret: publishable keys, client ids, public URLs.
- Obvious fake values in tests (`"test-token"`) that give access to nothing.
