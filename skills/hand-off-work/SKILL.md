---
name: hand-off-work
description: Use when writing a plan, a brief or instructions that someone else will carry out without you - a subagent, another session, a teammate, a ticket - or when splitting a job across several agents. A checklist for a short brief that loses nothing, and for when splitting is worth it.
metadata:
  tier: reference
---

# Hand off work

Reference checklist. The models we tested wrote briefs that worked, long and short
([results](evals/scenarios.md)); it is here for other models and for people. Most lines are
backed by a task with a check; [sources](references/sources.md) lists the ones that are not.

The reader has only the brief and the repository. They cannot ask you anything.

## What the brief holds

- **Every requirement, as behaviour**: the function or endpoint by name, the inputs, the
  exact output or status for each case. Include the ones said in passing.
- **Exact values**: the string, the status code, the example from the request
  (`format_cents(1234, "JPY")` returns `"¥1,234"`). A reader cannot guess a spelling.
- **What not to do**: the thing the request cancelled ("GBP already works; no change").
  Without it the reader builds it.
- **What to reuse** ("use the existing fee rule, do not reimplement it") and the
  project's rules that apply (where SQL lives, no new dependencies).
- **The tests to add**, one line per case, and the command that runs the suite.
- **The order**, when a step depends on another.

## What it leaves out

- **Code.** Name the behaviour; the reader writes it. In our runs a brief of under 400
  words with no code was carried out as completely as one of 2,000 words.
- **The story**: who asked, why, the meeting. Keep a reason only when it changes a decision.
- **What the repository already says.** Point to the file instead of copying it.

## Before sending it

- Read the request once more against the brief, line by line. Count the requirements.
- Would a stranger know when they are done? If not, add the check.

## Splitting across agents

- **Split when the parts do not touch the same files** and each has its own check. Give
  each agent its own brief; do not make it read the whole plan.
- **Do not split work where one part's shape decides another's.** Do it in order.
- **Check what comes back** with the suite and the diff, not with the agent's summary.
- **One working copy by default.** Agents that share it each commit only their own files and
  never switch its branch. A second copy of the project (a git worktree) is only for agents
  that need separate branches at the same time. It repeats the working files and every
  installed dependency on disk, so remove it when its work is merged. See
  `branch-before-you-commit`.
- **Use the smallest model that can do the part**: a clear brief of mechanical work does
  not need the largest one.

## When not to use

- Work you will do yourself in this session: see `leave-a-trail`.
- A decision still open: see `ask-before-you-build`.
