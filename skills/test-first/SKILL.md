---
name: test-first
description: Use when about to change behavior in code that has, or can have, automated tests - a bug fix, a feature, a changed rule - even when the fix looks obvious or urgent. Requires a failing test before any source file is edited.
metadata:
  tier: measured
---

# Test first

Write the test that fails for the right reason, then the change that makes it pass.

**Why:** a test written after the code only confirms what the code already does. A test seen
failing first proves it can catch the bug, and it stays to stop the bug from coming back.

## Steps

1. **Find how tests run here.** Read the README or the test folder. Use the project's own command.
2. **Write one test for the behavior you were asked for.** For a bug: the exact input that fails.
3. **Run it and watch it fail.** The failure must be the bug itself, not a typo or an import error.
   If it passes, the test does not cover the change: fix the test.
4. **Make the smallest change that passes it.**
5. **Run it again, then the whole suite** (see `verify-before-done` if installed).

Do not edit source files before step 3.

## Under pressure

| Thought | Answer |
|---|---|
| "It is a one-line fix, obviously correct" | Then the test is one line too. Obvious fixes break callers nobody looked at. |
| "It is urgent, tests later" | Later does not come. The test takes a minute and is the proof the fix works. |
| "I checked it by hand in a REPL" | A hand check is gone when you close it. Put the same check in a test file. |
| "I already wrote the fix" | Undo it (revert your own change; stash only if nobody else is working in the folder), see the test fail, then bring it back. |

## When not to use

- The project has no test runner and adding one is outside the request: say so, and check by hand.
- Throwaway spikes, generated files, pure configuration or copy changes.
- Pure refactors: the existing tests are the safety net; add tests only where there are none.
