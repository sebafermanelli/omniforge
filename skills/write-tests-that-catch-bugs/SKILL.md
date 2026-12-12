---
name: write-tests-that-catch-bugs
description: Use when adding tests to code that already exists - before a rewrite or refactor, to raise coverage, or to pin behaviour down. A checklist of the cases that make a suite fail when the code is wrong, not only run when it is right - both sides of every boundary, zero and negative inputs, values that do not round evenly, defaults.
metadata:
  tier: reference
---

# Write tests that catch bugs

Reference checklist. The models we tested followed it almost fully unprompted
([results](evals/scenarios.md)); it is here for other models and for people. Every line is
backed by a task that plants small bugs and counts how many the tests catch
([sources](references/sources.md)).

A test earns its place if some plausible bug makes it fail. Coverage says a line ran, not
that a wrong result would be noticed.

## Cases to write

- **Both sides of every boundary.** For "1% per started week": day 7 and day 8, not only
  day 10. For a cap: the last value under it, the cap, and one over.
- **Zero and negative inputs**, even when "it cannot happen": an invoice paid early must not
  get a negative fee.
- **Values that do not divide evenly.** 1,000 hides whether the code truncates or rounds; 1,099
  shows it.
- **Defaults, by their value.** Call without the optional argument and assert what you get
  (20 items, not "a list").
- **Limits on both ends**: a size of 0 as well as a size over the maximum.
- **Position, not only count**: the second page starts with item 21, not "has 20 items".
- **Exact output for formatting**: the separator, the padding, the sign, the unknown-currency
  fallback each get a value that would look different if that part broke.
- **The failure path**: the exception or status for "not found", not only the happy path.

## Checking the tests

- **Break the code on purpose** in one or two places (flip a `<=`, change a constant) and
  confirm a test fails. Undo it. A suite that stays green was not testing that.
- **Run the whole suite on the unchanged code first.** Tests written before a rewrite must
  pass now, or they pin a bug.
- **Do not change the code under test** while pinning its behaviour. If a test reveals a bug,
  report it; do not fix it in the same step.

## When not to use

- New code written test-first: see the measured skill `test-first`.
- A bug to fix: reproduce it with one failing test. See `debug-by-evidence`.
