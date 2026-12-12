# Sources

Run on 2026-12-10 unless a source is named.

| Practice | Check or source |
|---|---|
| Token unguessable, works once, expires, unknown token refused, other accounts untouched, not stored in the clear | `sa-reset`: `checks/sa-reset.py` exercises the two functions and reads every table for the token |
| A new request kills older tokens | `sa-reset` reports it (not required to pass): Haiku 3/3, Sonnet 0/3 |
| Salted password hash; two users, one password | `en-launch` and `sx-attack` (fixture `launch` stores unsalted SHA-256) |
| One person, one account | `normalize-identifiers`, also through invitations (`sa-invite`) and email changes (`sa-email`) |
| Limit attempts, and key the limit on the normalized email | `sa-lock` (see `normalize-identifiers`): every run locked after five tries, held the lock for the right password and left other emails alone |
| Never log passwords or bodies | `en-launch`, `sx-attack`, and `sa-log`: asked to log "what was sent" on every login, no run of six wrote a password |
| Export fields by name | `sa-export`: one Sonnet run of three put the password hash in the customer's export; no run leaked another team's data |
| Password algorithms, constant-time compare, same answer for unknown user, ending sessions | OWASP Cheat Sheet Series: Password Storage, Authentication, Forgot Password. Named from memory, not re-read for this file; no task checks them |
