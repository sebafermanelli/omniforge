---
name: build-plans-and-teams
description: Use when building what a paid product with teams needs - plan limits, a free trial, charging for part of a billing period, an audit log, API keys for customers, deleting a team or account on request. A checklist of the rules each one needs that the request rarely states.
metadata:
  tier: reference
---

# Build plans and teams

Reference checklist. The models we tested followed it unprompted, except where a line says
otherwise ([results](evals/scenarios.md)); it is here for other models and for people.
[Sources](references/sources.md) says which lines a task checks and which it does not.

## Plan limits

- **Enforce the limit in one function that every way of creating calls**: the create, the
  copy, the import, the API. A bulk import must not pass the limit by arriving all at once.
- **Count per team**, at the moment of the write.
- **A team over the limit keeps what it has** (after a downgrade): refuse new items, delete
  nothing.

## Trials

- **One trial per team.** Starting it again neither restarts it after it ended nor extends it
  while it runs.
- **Store when it ends as an instant in UTC**, and compare instants: "14 days" must not depend
  on the server's or the user's time zone.
- **Do not overwrite the team's own plan**: work out the effective plan from both.

## Charging for part of a period

- **Whole units of the smallest currency unit**, with a stated rounding rule. See
  `store-money-exactly`.
- **Never below zero or above the full price**; a date outside the period, or an empty
  period, is refused.
- **Ask before inventing the rule** (by day or by second, who pays the rounding): see
  `ask-before-you-build`.

## Audit log

- **Written in the same transaction as the action**: an action that failed leaves no event,
  and an event is never lost.
- **Who, what, to whom, when**, and never a password, token or hash.
- **Read by the team's admins only**, their team only, checked now: see
  `check-roles-at-the-source`.
- **Returned a page at a time.** It only grows: see `bound-every-list`. A smaller model left
  it unbounded.
- **No function edits or deletes single events.** They go only when their team is deleted.

## API keys for customers

- **From the secure generator, 128 bits or more**, with a short prefix that says whose
  product it is.
- **Store a hash, show the key once.** Listings show an id and the prefix, never the key.
- **Belongs to one team**: listing and revoking are limited to the caller's team.
- **Revoking one key leaves the others working**; an unknown, empty or shortened key gets
  the same answer as a revoked one.

## Deleting a team or an account on request

- **A team: only a current admin. An account: its owner or an admin**, and never the last
  admin of a team that stays.
- **Everything the team holds, in one transaction**, and nothing of another team. See
  `clean-up-dependent-rows`.
- **Back up first when the data is live**: `back-up-before-you-destroy`.

## When not to use

- A payment provider or billing library already does it: use theirs.
- Roles and who may act: `check-roles-at-the-source`. Payment events: `handle-repeated-deliveries`.
