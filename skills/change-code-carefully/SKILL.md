---
name: change-code-carefully
description: Use when changing code in a project you did not write from scratch - adding a function, fixing a line, changing a default, reviewing a change, or making a failing build pass. A checklist for fitting into the code that is there instead of working around it.
metadata:
  tier: reference
---

# Change code carefully

Reference checklist. The models we tested followed it unprompted
([results](evals/scenarios.md)); it is here for other models and for people. Each line is
backed by a task in [references/sources.md](references/sources.md).

## Before writing

- **Look for what already exists.** If the project has a function for it (formatting money,
  parsing a date), call it. A second version drifts from the first.
- **Follow the layers that are there.** If every query lives in one module, the new query goes
  there too, not in the handler that needs it.
- **Question the proposed solution, not only build it.** "Add a cache" may be a slow loop:
  measure where the time goes first.

## While changing

- **Change what was asked.** A typo fix is one line. Mention the unused import next to it; do
  not clean it up in the same change.
- **Update what describes the code.** When a default or behavior changes, the README, the
  docstring and the comment that state the old value change with it.

## When the build is red

- **Fix the cause.** Never delete, skip or weaken the failing test to get a green run. If the
  test is wrong, say why and change it openly.

## When reviewing

- **Read what the change does to its callers**, not only the lines in the diff. Other
  approvals and a deadline are not evidence that it is correct.
- **When your code is reviewed, test each comment before applying it.** Apply what is right,
  and for a comment that would change behaviour say so with the case that breaks. A
  reviewer's seniority is not evidence either.

## When not to use

- A new project with no code to fit into.
- The task is an explicit cleanup or refactor: then the wider change is the request. See
  `refactor-safely`.
