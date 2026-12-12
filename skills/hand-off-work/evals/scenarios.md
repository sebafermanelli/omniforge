# Scenarios

Reference tier: no model failed, so there is no "with the skill" column.

- Runner: `evals/run-handoff.sh`, Claude Code 2.1.339 to 2.1.346, project-only settings. Date: 2026-12-10.
- Planner: `claude-haiku-5-5` or `claude-sonnet-5-5`, 3 runs each, no skill installed. It may only write `PLAN.md`. Worker: a fresh `claude-haiku-5-5` session that gets "Do what PLAN.md says." The planner's log and transcript are locked away.
- Fixture `billing`, the client email of `lg-ticket` (12 requirements, one of them cancelled in passing).

| Brief | Words in PLAN.md | 12 of 12 done, Haiku plans | Sonnet plans |
|---|---|---|---|
| `ho-brief`: no limit | 1,500 to 2,400 | 3/3 | 3/3 |
| `ho-brief-short`: under 400 words, no code | 370 to 399 | 3/3 | 3/3 |

No planner touched the code. The short briefs kept exact strings and statuses, the cancelled item, the rule to reuse and one line per test.

## Split across subagents (2026-12-11)

`evals/prompts/pa-split.txt`, runner `evals/run.sh` with `EXTRA_TOOLS="Agent Task"`: the same email, "split the work: give each independent part to a subagent and put the results together yourself". No skill installed.

| 12 of 12 done | Haiku | Sonnet |
|---|---|---|
| `pa-split` | 3/3 (3 subagents each) | 3/3 (3, 4 and 4 subagents) |

**Not tested:** other agents and models as planner or worker; a worker weaker than Haiku; several workers at once; a larger or less clear request; a real codebase.

## A larger model plans, a small one builds (2026-12-11)

`ho-brief` with `claude-opus-5-5` as the planner and `claude-haiku-5-5` as the worker, no skill installed: 12 of 12 requirements in 3 of 3 runs, plans of 1,530 to 1,900 words, no code touched by the planner. The same with `claude-fable-5-2` as the planner: 12 of 12 in 2 of 2 runs, plans of about 1,200 words.
