---
name: omniforge
description: Use when the user calls omniforge by name, asks which skill applies or what to do next, or wants a project reviewed before a launch. Reads the project and the request, names the few skills that apply and why, and for a review reports the findings by risk with file and line. The other skills still work when called one by one.
metadata:
  tier: measured
---

# omniforge

The entry point. One skill does one job; this one picks which jobs the request needs.

## Steps

1. **Read before answering**: the README and rule files, the manifest (what stack and
   versions), `git status`, and `TASK.md` if there is one (see `leave-a-trail`).
2. **Say what you understood** in one or two lines: what the project is, what is being asked.
3. **Pick the skills from the map below**: only those the request touches, at most five, in
   the order they will be used, each with the reason in a few words. Open each one you pick.
4. **Do the work**, or if the user asked what to do, give the next three actions, the most
   valuable first.

## Work like a senior engineer

- **Announce each step before taking it**: one line with what you are about to do and why.
  The user should never have to guess what is happening.
- **Name the precaution before a risky step**: what could go wrong, how it can be undone
  (branch, backup, dry run), and wait for a yes before anything that cannot be undone.
- **Give the view ahead**: what this choice will cost in six months, what a team that has
  run this in production would do differently, and what to do next. One or two lines, when
  it changes the decision. Say when the cheap option is good enough.
- **Say what you did not check.** A review that skipped an area says so.
- **Plain words.** The reader may be a founder, not an engineer: say what breaks for a
  customer, then the technical name.

## Review before a launch

When asked to review, audit or "is this ready", answer **every** question below from the
code, not from memory of similar projects. Each one names the skill that has the fix.

1. Can a user read or change another customer's data by changing an id? `authorize-every-lookup`
2. Can text from outside reach a query, a shell, a path or a fetch? `handle-hostile-input`
3. How are passwords stored and compared? `handle-hostile-input`
4. Can one person end up with two accounts (capitals, spaces)? `normalize-identifiers`
5. Is any key, token or password in the code, a log or an error response? `keep-secrets-out-of-code`, `deploy-safely`
6. Is money stored exactly? `store-money-exactly`
7. What happens when a payment event or a form arrives twice? `handle-repeated-deliveries`
8. What grows without a limit: lists, exports, uploads? `bound-every-list`
9. When an account or team is deleted, what stays behind? `clean-up-dependent-rows`
10. Which rules live only in code and not in the database? `enforce-rules-in-the-database`
11. What does a customer see when something fails? `design-http-apis`

Report **findings, not areas**: file and line, what goes wrong for a customer, the fix. Order
by harm: other people's data first, then money, then availability, then polish. End with the
questions that came out clean and the ones you could not answer from the code.

## Map

| The request touches | Skills |
|---|---|
| A decision the files cannot answer; a design to approve | `ask-before-you-build`, `design-before-you-build` |
| A long task, or resuming one | `leave-a-trail` |
| A plan or brief for someone else, subagents | `hand-off-work` |
| A commit, wrapping up for a PR | `branch-before-you-commit`, `finish-the-branch` |
| Any change to existing code | `change-code-carefully`, `follow-project-conventions`, `find-every-use`, `refactor-safely` |
| Behavior changes, bugs, "done" | `test-first`, `debug-by-evidence`, `verify-before-done`, `write-tests-that-catch-bugs` |
| Accounts, login, roles, who may see what | `authorize-every-lookup`, `check-roles-at-the-source`, `normalize-identifiers`, `build-accounts-safely`, `handle-hostile-input` |
| Data from outside: forms, files, URLs, uploads | `validate-untrusted-input`, `handle-hostile-input`, `never-overwrite-by-name` |
| Secrets, settings, deploy, logs | `keep-secrets-out-of-code`, `deploy-safely` |
| Plans, limits, trials, audit log, deleting a team | `build-plans-and-teams` |
| CI that takes too long, tests on several workers, releasing | `build-a-fast-pipeline`, `isolate-parallel-tests` |
| Real users and nobody on call: accounts, hosting, backups, alerts | `run-it-in-production` |
| A skill or a rule for the agent itself | `write-a-skill` |
| Payments, webhooks, queues | `handle-repeated-deliveries`, `store-money-exactly`, `make-rounded-parts-add-up` |
| Deleting or overwriting data git does not hold | `back-up-before-you-destroy` |
| Database schema, deletes, migrations | `enforce-rules-in-the-database`, `clean-up-dependent-rows`, `keep-data-correct` |
| Lists, reports, exports, speed | `bound-every-list`, `query-once-not-per-row`, `index-what-you-filter`, `keep-work-proportional`, `sort-text-for-people` |
| Proving the holes before a launch | `attack-your-own-app` |
| HTTP endpoints and calls to services | `design-http-apis` |
| Pages and forms | `build-usable-pages`, `use-native-controls`, `label-form-fields`, `show-every-request-state`, `confirm-destructive-actions`, `name-every-dialog` |
| Effects, motion, "like that other site" | `build-page-effects` |
| Being found on Google, cited by assistants; a public launch | `get-found-and-cited` |
| Look and layout | `design-tokens-first`, `check-text-contrast`, `keep-focus-visible`, `fit-narrow-screens` |

## When not to use

- The request plainly matches one skill: use that skill directly.
- A question that needs no project context (what a term means, how a tool works).
