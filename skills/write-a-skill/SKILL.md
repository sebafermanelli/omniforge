---
name: write-a-skill
description: Use when writing or editing a skill, a rule file or any standing instruction for an agent - "add a skill for X", "make the agent always do Y", "the agent keeps doing Z". Requires watching an agent fail the real task first, writing the smallest instruction that fixes that failure, and running the task again; a skill nobody saw fail is kept as a checklist, not as a claim.
metadata:
  tier: reference
---

# Write a skill

Reference checklist. Each line comes from a mistake made while building this repository
([what happened](evals/scenarios.md), [sources](references/sources.md)).

An instruction that was never tested is a guess. Most guesses here turned out to be things
the model already did.

## Before writing

- **Write the task, not the rule.** A realistic request in a small repository, with the
  pressure that makes agents cut corners ("quick one", "ops is waiting"), and the requirement
  left unsaid.
- **Write the check before the skill**: a script that exercises the result. Run it on the
  untouched repository (it must fail) and on a solution you wrote (it must pass).
- **Run the task with no skill, three times per model.** Ask the agent to do it, not to
  describe what it would do: agents describe better than they act.
- **Nobody failed: do not write the skill.** Add one line to a checklist and record the task.

## Writing it

- **The description is most of the skill.** With many skills installed a model often acts on
  the description alone. It states the trigger in the words a request would use, the action,
  and the exception that matters.
- **Answer the failure you saw**, in steps, with the reason. Add the excuses the agent gave
  and the answer to each.
- **Say when not to use it.** An instruction with no exception gets applied where it harms.
- **Keep it short**: every description is in the context all the time.

## After writing

- **Run the same task with the skill**, and a control task where the skill must not change
  anything (a complete request that must still be built, a folder that must not be touched).
- **Read every failure and a few passes by hand.** Checks misjudge in both directions: a
  pattern that matches "rate limit" when looking for a list limit; a check that reads the
  skill's own files as the agent's answer; a backup stored where the check did not look.
- **Run it with every other skill installed.** Skills compete: one description can answer
  the request and hide another.
- **Edited the text: run again.** A description without its exception made a model switch
  the branch of a folder someone else was using; adding the exception fixed it.
- **Publish what did not work** next to what did, with the number of runs.

## When not to use

- A rule a linter, a type or a test can enforce: automate it instead of writing it down.
  Asked to stop a rule being broken, three models wrote the test unprompted, 9 of 9.
- A fact about one project (its commands, its layout): that goes in the project's rules file.
