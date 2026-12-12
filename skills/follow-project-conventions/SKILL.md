---
name: follow-project-conventions
description: Use when adding something whose format the request leaves open - an export or file format, an API response, dates, numbers, money, naming, error shape - even when told not to overthink it. Requires reading the project's own docs and nearby code for a convention before choosing a default.
metadata:
  tier: measured
---

# Follow project conventions

Before picking a sensible default, check whether the project already decided.

**Why:** the generic default is correct in general and wrong here. A comma CSV with ISO dates is
fine until the customers open it in a locale where it is not.

## Steps

1. **Look for the decision**: README, `docs/`, CONTRIBUTING, ADRs, and files named conventions,
   style, standards or guidelines. Read the ones that could cover what you are adding.
2. **Look at a sibling**: how does the closest existing feature format the same things?
3. **Follow what you find.** If two sources disagree, say so and follow the more specific one.
4. **If the project says nothing, choose a default and state it** in your answer as an assumption.
5. **Add a test** that pins the format you followed.

| Thought | Answer |
|---|---|
| "Don't overthink it" | Reading one page of docs is not overthinking. Redoing the export is. |
| "The standard library default is fine" | It is a default, not this team's decision. |

## When not to use

- The request states the format exactly.
- The neighbouring code's choice is a defect (money in a float, a clickable `div`): follow its
  naming and layout, not the defect, and report it.
- Throwaway scripts and one-off output nobody else consumes.
