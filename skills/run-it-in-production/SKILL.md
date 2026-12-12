---
name: run-it-in-production
description: Use when an app is about to have real users or already has them and nobody is on call - choosing where to host, protecting the accounts that can deploy or read the database, releasing a change, backups, finding out when it breaks. A checklist for a founder or a small team without an operations person.
metadata:
  tier: reference
---

# Run it in production

Reference checklist. No task measures these lines: most are things an agent cannot do for
you, or that cannot be checked in a repository; a few point to the skill that measures them. [Sources](references/sources.md) says where each comes from.

## Accounts that can break everything

- **Turn on two-step sign-in** on the code host, the hosting, the database, the domain
  registrar and the email they recover through. An agent cannot do this: ask the owner.
- **If the app offers two-step sign-in, the server enforces it.** A screen that can be
  skipped by calling the API is no protection.
- **Each person, bot and key gets the least it needs**, and its own key. A shared key cannot
  be taken from one person.
- **A leaked key is rotated**, not deleted from the code (`keep-secrets-out-of-code`).

## Where it runs

- **Managed hosting and a managed database**, until there is a reason not to. Someone else
  patches the server at night.
- **HTTPS everywhere**, and a provider that encrypts stored data.
- **Passwords go to a sign-in service or a slow hash**, never stored as typed
  (`build-accounts-safely`).

## Releasing

- **Nothing goes straight to production**: every change is seen on a preview first.
- **Small changes.** A release with one change says what broke.
- **Know the way back before releasing**: the provider's rollback to the previous deploy, and
  whether the data change survives it (`keep-data-correct`).

## Backups

- **A backup counts once it has been restored**, into an empty database, at least once.
  Write the command down.
- **Know what the plan includes.** Free tiers often have no automatic backups: export on a
  schedule.
- Before a destructive change: `back-up-before-you-destroy`.

## Finding out

- **Errors reach a person**: an error tracker or an alert on the logs, to a channel that is
  read. The user must not be the monitor.
- **Tests for what cannot break**: sign-in, payments, permissions.
- **Limit requests** on sign-in and on anything that costs money per call, and answer 429
  (`design-http-apis`).

## Working with agents

- **One session writes, another reviews**, a different model if you have one, asked to find
  faults, not to approve
  (`omniforge` review, `attack-your-own-app`).
- **Read what comes back.** Ask for it short, and ask about what you do not understand.
- **Keep the context in the repository** (`leave-a-trail`).

## When not to use

- A prototype nobody else uses.
- A team with an operations person and its own runbooks: follow those.
