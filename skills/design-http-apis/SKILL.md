---
name: design-http-apis
description: Use when adding or changing an HTTP endpoint or a client that calls one - choosing a method or status code, shaping an error body, paginating, retrying, setting a timeout, deprecating a version. A checklist of what the HTTP standards and long-running services say, so clients can retry safely and tell one failure from another.
metadata:
  tier: reference
---

# Design HTTP APIs

Reference checklist. Each line has a primary source or a check in
[references/sources.md](references/sources.md). The lines marked "checked" were also followed
unprompted by the models we tested ([results](evals/scenarios.md)); the rest are source only.

## Methods

- **`GET` never changes state.** Clients, caches and crawlers repeat safe methods freely.
- **`PUT` and `DELETE` are idempotent; `POST` and `PATCH` are not.** Do not retry a `POST` or
  a `PATCH` blindly, and do not promise that a `PATCH` is repeatable unless you made it so.
- **A `POST` that must not run twice takes an idempotency key.** Record the key under a unique
  constraint in the same transaction as the work; the same key with a different body is an error (422 in
  the IETF draft). See the measured skill `handle-repeated-deliveries`.

## Status codes

- **201 for a creation, with `Location`** pointing at the new resource.
- **400 for a request that cannot be read** (malformed, a page that is not a number).
  Checked.
- **422 for a well-formed request the server cannot process; 409 for a conflict with the
  current state** (already paid, duplicate). Checked for 409.
- **401 means "not authenticated"** and carries `WWW-Authenticate`. **403 means "understood,
  refused".** To hide that a resource exists, answer 404 instead. Checked for 404 on a
  missing record.
- **429 and 503 may carry `Retry-After`.** Send it when you know when to come back.
- **Guard against lost updates** with `ETag` and `If-Match`: a stale write does not run (412).

## Error bodies

- **One shape for every error**, for example Problem Details (`application/problem+json`:
  `type`, `title`, `status`, `detail`, `instance`).
- **The client gets a generic message; the detail goes to the server log.** No stack trace,
  SQL text or internal path in a response.

## Lists

- **Always order, always bound.** Without `ORDER BY` a page is an unpredictable subset. See
  the measured skill `bound-every-list`.
- **A large `OFFSET` is slow**: skipped rows are still computed. For deep paging use a cursor
  on an indexed, unique order.
- **A total next to a page counts with the same filter as the page.** Checked without a filter.

## Calling other services

- **Set a timeout on every remote call**, one that cancels the call
  (`AbortSignal.timeout(ms)` passed to `fetch`), not a timer that only stops waiting.
- **Retry only what is idempotent**, with exponential backoff, a cap and jitter, a bounded
  number of times.

## Dates and versions

- **Timestamps travel as RFC 3339 with an offset**: `2026-04-12T23:20:50Z`.
- **Announce removal in headers**: `Deprecation` is a date (`@1688169599`), `Sunset` is an
  HTTP date.

## When not to use

- The project already has an API contract or style guide: follow it, and report where it
  differs from a standard.
- GraphQL, gRPC and message queues: other rules apply.
