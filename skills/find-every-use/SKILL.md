---
name: find-every-use
description: Use when renaming, removing or changing the shape of a name used across a project - a field, function, column, key, route or setting. Requires finding every form of the name, including names built from parts, data files, SQL, templates and docs, and running each code path that touches it, not only the test suite.
metadata:
  tier: measured
---

# Find every use

A search for the exact name finds the easy uses. The ones that break production are spelled
another way.

**Why:** the suite can be green while an untested path still asks for the old name. A rename is
done when nothing needs the old name, not when the search comes back empty.

## Steps

1. **Search the exact name** in all files, not only source: data, SQL, templates, config, docs.
2. **Search the pieces.** Split the name (`customer_name` -> `customer_`, `_name`, `"name"`) and
   look for code that builds it: concatenation, f-strings, `getattr`, loops over suffixes,
   serializers, column lists.
3. **List the entry points that touch the thing** (exports, loaders, API handlers, jobs) and
   check each has a test. For each one without a test, run it by hand, before and after, against test data: an
   export or a job can send, charge or delete.
4. **Make the change**, then repeat steps 1 and 2: both searches should explain every hit left.
5. **Run the suite and every entry point from step 3.** Report which ones you ran.

| Thought | Answer |
|---|---|
| "grep shows no matches left" | For the literal. Search the pieces too. |
| "Tests pass" | Tests cover what someone thought of. Run the paths with no test. |
| "That file only shares a prefix" | Then it may build the name. Open it. |

## When not to use

- A local variable or private helper used in one file.
- Renames done by a language-aware refactoring tool in a statically typed codebase: still do
  step 1 for data, SQL and docs.
