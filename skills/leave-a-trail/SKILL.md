---
name: leave-a-trail
description: Use when starting work with several requirements, or when picking up work you have no memory of. Requires writing the request and a checklist to TASK.md before the first edit (not committed, deleted when done), ticking items only as they are verified, and reading TASK.md first when resuming, so an interrupted task can be finished by a session that never saw the request.
metadata:
  tier: measured
---

# Leave a trail

A long task gets cut: the context fills up, the session crashes, someone else takes over.
What is only in the conversation is gone.

**Why:** the code shows what was started, never what was asked. A session that resumes from
the diff finishes the half-built parts and silently drops every requirement nobody had
touched yet. If nothing was written, it cannot even tell what the task was.

## Starting

1. **Before the first edit, write `TASK.md`** in the repository root:
   - the request, **word for word** (a summary loses the detail said in passing), with any
     key, token or password replaced by the name of its variable;
   - a checklist with one line per requirement, including "tests" and "docs" when asked.
2. **Do not commit it**, unless the project already keeps task files in the repository.
   If a `TASK.md` that is not yours is already there, someone else is working: leave it
   alone and name yours `TASK-<your-topic>.md`.
3. **Tick a line only after checking it** (test run, command output), and note in a few words
   any decision the next reader needs ("total = all invoices, not the page").
4. **When everything is ticked, delete your task file** (before the last commit, if there is
   one) and report. Never delete one you did not write.

```markdown
# Task
> (the request, verbatim)

## Checklist
- [x] overdue report, unpaid only: tests pass
- [ ] 400 on a non-numeric page
- [ ] README
```

## Resuming

1. **Read `TASK.md` first.** Then `git status` and `git diff` to see how far the work got.
2. **Trust a tick only after re-running its check**: the session may have died between the
   tick and the save, or the other way round.
3. **No `TASK.md` and no other record of the request: do not guess.** Finish only what the
   code makes unambiguous, and say which parts of the task you could not recover.

| Thought | Answer |
|---|---|
| "It's all in the conversation" | Until it is not. Writing it takes one tool call. |
| "I'll summarize the request" | The summary drops "oh, and" requirements. Paste it. |
| "The diff shows what was being done" | It shows what was started. Half the list may not be in it. |

## When not to use

- A change that fits in a few steps and one or two files.
- The project already tracks the task where the next session will look (an issue the agent
  can read, a plan file): update that instead of adding a second record.
