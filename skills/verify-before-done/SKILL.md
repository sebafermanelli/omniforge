---
name: verify-before-done
description: Use when about to say that work is done, fixed, passing or ready - before the final message, a commit or a pull request. Requires a run of the whole test suite, with the command the project documents, after the last edit; a single test file or an earlier run does not count.
metadata:
  tier: measured
---

# Verify before done

"Done" is a claim about the whole project, so check the whole project, now, and report what the
check printed.

**Why:** a change that passes its own test can still break a caller in another file. A result from
before your last edit says nothing about the code as it is.

## Steps

1. **Find the project's own check commands** in the README, the manifest or the CI file: tests,
   and lint, types or build if the project has them.
2. **Run the full test suite after your last edit.** Not one file, not an earlier run, not a
   one-off script.
3. **If the command does not start** (tool not installed, wrong runner), that is not a result.
   Read the README and try the project's command before giving up.
4. **Read the output.** A failure in a file you did not touch is yours until shown otherwise:
   your change is the first suspect.
5. **Fix and run again**, or stop and report.

## The final message

- State what you ran and its result, in numbers: "`python3 -m unittest discover tests`: 8 passed".
- If something failed or could not run, say it first, not last, and do not call the work done.
- Do not hand the user a check you could have run yourself.

| Thought | Answer |
|---|---|
| "My test passes" | The request was a working project, not a passing test. Run everything. |
| "I ran it before the last small edit" | Small edits break things. Run it again. |
| "The runner is not installed, so I cannot test" | Look for the command the project documents. |
| "No time for the full suite" | Say how long it takes and run it, or report the work as unverified. |

## When not to use

- Answers and explanations where nothing was changed.
- Work in progress that you report as in progress.
