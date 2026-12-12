# Sources

Pages read on 2026-12-11. No task measures these lines: most ask for an action outside the repository.

| Practice | Source |
|---|---|
| Two-step sign-in for all users, and first for administrators; every way of signing in requires it, "a separate API" included | OWASP Multifactor Authentication Cheat Sheet |
| Passwords never stored as typed; a slow hash (Argon2id, scrypt, bcrypt for old systems, PBKDF2) | OWASP Password Storage Cheat Sheet |
| Rotate a secret at once on suspected compromise; least privilege for secrets | OWASP Secrets Management Cheat Sheet; `keep-secrets-out-of-code` has a task for it |
| Deny by default; access rules only count in trusted server-side code | OWASP Top 10 2021, A01 Broken Access Control |
| 429 Too Many Requests, with an optional `Retry-After` | RFC 6585, section 4 |
| Limit failed sign-in attempts | OWASP Authentication Cheat Sheet, "Login Throttling" |
| A review pass finds what the writing pass missed | `omniforge` review and `attack-your-own-app` scenarios: a separate session, the same model family. A second model family was not tried |

"Its own key for each person and bot" is not a rule on those pages: the secrets page only says shared secrets make a leak hard to trace.

Common practice, not checked against a page: managed hosting first, preview before production, small releases, a restored backup, errors sent to a person. The list follows a public "vibe engineering" checklist a user sent on 2026-12-11; its claims about specific providers were not verified and are left out.
