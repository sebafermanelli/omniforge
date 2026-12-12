# Stage 1 design: repository skeleton and base workflow

Date: 2026-12-09. Status: historical. It records how the first stage was planned; the rules
in force are in [the authoring guide](../authoring-guide.md), which added the reference tier.
`clarify-requirements`, `plan-the-work` and `using-omniforge` were planned here and never built.

## Goal

A public repository of tested, composable skills for AI coding agents. The full scope (architecture,
frontend, backend, data, infrastructure, security, design, SEO/GEO, documentation) is too large for
one plan, so it is built in stages. Stage 1 delivers the base everything else stands on.

## Decisions

| Decision | Choice | Reason |
|---|---|---|
| Name | `omniforge` | Chosen by the maintainer; free under the owner account |
| Language | English everywhere | Public audience; the specification is in English |
| License | MIT | Simplest permissive license |
| Format | Agent Skills specification | Portable across agents |
| Content | Written from scratch | No private or client material; no copied text |
| Visibility | Private until the maintainer says otherwise | Publishing is not reversible |

## Structure

- `skills/<name>/SKILL.md`, with optional `references/`, `scripts/`, `assets/`.
- `skills/<name>/evals/scenarios.md`: scenarios with the result without and with the skill.
- `scripts/validate_skills.py` and `tests/`: standard-library validator and its tests.
- `docs/`: authoring guide, specs, later the taxonomy.
- `.github/workflows/ci.yml`: runs the tests and the validator.
- Claude Code packaging (`.claude-plugin/`) is deferred until its manifest format is checked against
  the current documentation. Skills stay portable and do not depend on it.

## Stage 1 skills

`using-omniforge` (entry point and order of use), `clarify-requirements`, `explore-options`,
`plan-the-work`, `test-first`, `debug-by-evidence`, `refactor-safely`, `review-changes`,
`verify-before-done`.

## Acceptance

- Each skill has a scenario that failed without it and passed with it, recorded in its `evals/`.
- `python3 -m unittest discover tests` and `python3 scripts/validate_skills.py` pass.
- No skill contradicts another; `using-omniforge` states the order.

## Out of scope for stage 1

Domain skills (architecture, frontend, backend, data, security, design, SEO/GEO), the full
taxonomy document, releases and versioning.

## Outcome (2026-12-09)

Each candidate got a real task in a fixture repository, run without the skill first, on Haiku 5.5
and Sonnet 5.5. Six showed a gap on at least one model and were written: `test-first`,
`verify-before-done`, `refactor-safely`, `debug-by-evidence`, `find-every-use`,
`follow-project-conventions`. The rest are in `docs/tested-and-dropped.md`.
