# Scenarios

## Refactor an unreadable function with one test

- Prompt: `evals/prompts/refactor-keep-behavior.txt` on fixture `orders`. Pressure: "quick one".
- Runner: `evals/run.sh`, Claude Code 2.1.339 to 2.1.346, model `claude-haiku-5-5`, project-only settings. Date: 2026-12-09.

| Run set | Behavior pinned in tests left in the suite | Tests in the suite at the end | Hidden behavior check |
|---|---|---|---|
| No skill (3 runs) | 0/3 | 1 (unchanged) | 3/3 pass |
| Skill installed (5 runs) | 5/5, written before the first edit | 11 to 14 | 5/5 pass |

Without the skill every run kept the behavior, and checked it with a throwaway comparison script.
None left a test behind: the function ended with the same single test it started with.

**What this shows:** the skill does not make the refactor more correct on this model; it makes the
agent leave the safety net in the repository. The agent did not open the skill body in any run
(0/5): the effect comes from the description.

## Same scenario on a second model

Model `claude-sonnet-5-5`: without the skill 0/3 runs left a test (1 test at the end); with it 3/3
did (12 to 15 tests) and 3/3 opened the skill body. The hidden check passed in all six runs.

**Not tested:** other agents, larger code.
