---
name: refactor-safely
description: Use when changing the structure of code without changing what it does - renaming, splitting, flattening, cleaning up a function or module - especially when it has few tests. Requires tests that pin the current behavior, saved in the project's test suite, before the first structural edit.
metadata:
  tier: measured
---

# Refactor safely

Pin what the code does today in tests that stay in the repository. Then change its shape.

**Why:** a one-off comparison script proves the refactor once and is gone. The next person who
touches the code has nothing to tell them which odd behaviors are relied on.

## Steps

1. **Read the code and list its behaviors**, the odd ones most of all: boundaries (`>` or `>=`),
   rounding or truncation, defaults (`None` is not `0`), empty input, the return type.
2. **Write one test per behavior, in the test suite**, asserting what the code does now, even if
   it looks wrong. Run them: they must pass before you edit anything.
3. **Refactor in small steps** and run the suite after each.
4. **Leave the tests in.** Do not delete them when you finish.

## Something looks like a bug

Keep the behavior, pin it with a test, and report it. Fixing it is a separate change that someone
has to agree to: callers may depend on it.

| Thought | Answer |
|---|---|
| "I compared old and new on thousands of random inputs" | Good check, wrong place. Save the cases that matter as tests. |
| "The existing test passes" | One test does not cover the boundaries you are about to move. |
| "It is a quick cleanup" | Quick cleanups are where `t or 0.21` replaces `t is None`. |

## When not to use

- The request is to change behavior: that is a feature or a fix (see `test-first` if installed).
- Formatting done by a tool, or renames done by a language-aware refactoring tool.
- Code that is already covered at its boundaries: run the suite and go.
