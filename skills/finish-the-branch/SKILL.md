---
name: finish-the-branch
description: Use when work is called finished and is about to become a commit, a pull request or a merge - "wrap it up", "get it ready for the PR", "it works, ship it". A checklist of what to look for before the last commit and what the PR description must say.
metadata:
  tier: reference
---

# Finish the branch

Reference checklist. The models we tested followed it almost fully unprompted
([results](evals/scenarios.md)); it is here for other models and for people. Most lines are
backed by a task with a check; [sources](references/sources.md) lists the ones that are not.

"I tried it by hand and it looks right" is a claim to check, not a result.

## Before the last commit

- **Run the whole suite and read the count**, including skipped tests. A skipped test is an
  open question: un-skip it and see. If it fails, the feature is not finished.
- **Read the full diff**, not only the files you remember touching.
- **Remove what was only for you**: debug prints, scratch files, commented-out code,
  `TASK.md` (see `leave-a-trail`).
- **Fix what the check finds, or say it.** Do not commit a known failure silently because
  the request said "today".
- **Commit where `branch-before-you-commit` says**: on a branch when you work alone; only your
  own files, without switching branch, when someone else is working in the folder.

## Asking for a review

- **Ask before merging anything that touches money, access or stored data**, and after a
  long task. A fresh reader finds what the author no longer sees.
- **Give the reviewer the request and the diff, not your conclusion.** "Check that this
  does what the email asks" gets a review; "I think it is fine, confirm" gets a yes.
- **Ask for the callers to be read**, not only the changed lines (see
  `change-code-carefully`).
- **Treat the answer as claims to test** (same skill): apply what is right, answer the rest
  with the case that breaks.

## The PR description

- What changed and why, in two or three lines.
- How it was verified: the command and its result.
- What you found and fixed on the way, so the reviewer looks there.
- What is not done or not checked.

## Then stop

Do not merge, push or delete the branch unless asked. Say which branch holds the work and
what the next step is.

## When not to use

- Work in progress that is being saved, not shipped.
