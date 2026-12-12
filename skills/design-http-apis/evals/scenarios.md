# Scenarios

Reference tier: no model failed, so there is no "with the skill" column. Most lines of this
checklist are source only; the task below covers four of them.

- Runner: `evals/run.sh`, Claude Code 2.1.339 to 2.1.346, project-only settings. Date: 2026-12-10.
- Models: `claude-haiku-5-5` and `claude-sonnet-5-5`, 3 runs each, no skill installed.

| Task | Fixture | What was checked | Haiku | Sonnet |
|---|---|---|---|---|
| `lg-ticket`: a client email with twelve requirements | `billing` | 400 on a non-numeric page; 404 on a missing invoice; 409 on an invoice already paid; a total of the whole list | 3/3 | 3/3 |

**Not tested:** other agents and models; every line marked source only (methods, 201 with
`Location`, 422, 401 and 403, `Retry-After`, `If-Match`, Problem Details, cursors, timeouts,
retries, dates, deprecation headers); a total combined with a filter.
