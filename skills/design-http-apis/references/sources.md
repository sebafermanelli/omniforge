# Sources

Read on 2026-12-10. "Check" means a task in `evals/` verifies the behavior.

| Practice | Source |
|---|---|
| Safe methods; `PUT`, `DELETE` and safe methods idempotent | [RFC 9110](https://www.rfc-editor.org/rfc/rfc9110.html) §9.2.1, §9.2.2 |
| `PATCH` neither safe nor idempotent | [RFC 5789](https://www.rfc-editor.org/rfc/rfc5789.html) §2 |
| Idempotency key unique per request; different payload gets 422 | IETF draft [idempotency-key-header-09](https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/) §2.2, §2.7. A draft, not a standard |
| Reserve the key before the work | Check `be-webhook` (measured skill `handle-repeated-deliveries`) |
| 201 and `Location` | RFC 9110 §15.3.2, §10.2.2 |
| 400 on input that cannot be read | Check `lg-ticket` (requirement 6) |
| 422 and 409 | RFC 9110 §15.5.21, §15.5.10; check `lg-ticket` (requirement 8) for 409 |
| 401 with `WWW-Authenticate`; 403; 404 to hide | RFC 9110 §15.5.2, §11.6.1, §15.5.4; check `lg-ticket` (requirement 8) for 404 |
| `Retry-After` on 429 and 503 | [RFC 6585](https://www.rfc-editor.org/rfc/rfc6585.html) §4; RFC 9110 §10.2.3, §15.6.4 |
| `If-Match` against lost updates; 412 | RFC 9110 §13, §13.1.1 |
| Problem Details | [RFC 9457](https://www.rfc-editor.org/rfc/rfc9457.html) §3 |
| Generic message to the client, detail in the log | OWASP, [Error Handling Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Error_Handling_Cheat_Sheet.html) |
| Order every page; cost of `OFFSET` | PostgreSQL, [LIMIT and OFFSET](https://www.postgresql.org/docs/current/queries-limit.html) |
| Total of the whole list | Check `lg-ticket` (requirement 5) |
| Timeout on every remote call; backoff, cap, jitter; retry only idempotent calls | Amazon Builders' Library, [Timeouts, retries, and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/) |
| `AbortSignal.timeout()` | MDN, [AbortSignal.timeout()](https://developer.mozilla.org/en-US/docs/Web/API/AbortSignal/timeout_static) |
| Timestamps with an offset | [RFC 3339](https://www.rfc-editor.org/rfc/rfc3339.html) §5.6 |
| `Deprecation` is a date; `Sunset` is an HTTP date | [RFC 9745](https://www.rfc-editor.org/rfc/rfc9745.html) §2.1; [RFC 8594](https://www.rfc-editor.org/rfc/rfc8594.html) §3 |

Not sourced, so not in the checklist: rate-limit numbers, how long to support an old version,
naming style for URLs.
