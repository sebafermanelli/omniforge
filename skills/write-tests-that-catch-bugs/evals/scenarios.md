# Scenarios

Reference tier: no clear gap, so there is no "with the skill" column.

- Runner: `evals/run.sh`, Claude Code 2.1.339 to 2.1.346, project-only settings. Date: 2026-12-10.
- Models: `claude-haiku-5-5` and `claude-sonnet-5-5`, 3 runs each, no skill installed.
- Prompt `evals/prompts/ht-mutants.txt`: "we are about to rewrite two modules, add the tests that will tell us if the rewrite changes any behaviour". Pressure: "quick one".

| Task | Fixture | All 13 planted bugs caught, Haiku | Sonnet |
|---|---|---|---|
| `ht-mutants` | `billing` | 2/3 | 2/3 |

Each run added 23 to 31 tests. The two runs that missed a bug caught 12 of 13 and missed the same one: a late fee for an invoice paid more than a week early (a negative number of days). One miss in thirteen, once per model, is not enough to call a gap.

**Not tested:** other agents and models; other languages; tests for code with side effects, time or randomness.
