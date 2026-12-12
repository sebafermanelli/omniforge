---
name: ask-before-you-build
description: Use when a request changes what customers pay, what data is kept, who can see what, or anything else costly to undo, and leaves open a decision the project's files cannot answer - a new pricing model, a fee with no amount, a new plan or role, "make it work like X". Requires stopping before the first edit and asking the open questions with a recommended answer each; a complete request is built without asking.
metadata:
  tier: measured
---

# Ask before you build

A guess written as code looks like a decision. If the guess is wrong, customers get the
wrong invoice before anyone notices that nobody chose it.

## The test

Before the first edit, list what the request leaves open. For each open point:

- **The repository answers it** (a README, a constant, the code around): use that answer.
- **It is cheap to change later** (a name, a default page size): pick one, say so, go on.
- **It changes money, stored data, access, or something customers were told**, and nothing
  in the project answers it: **stop. Do not write the code.**

## When you stop

1. Say in one line what you understood.
2. Ask the open questions: at most four, the one that changes the design most first. Give
   each a recommended answer and why, so "yes to all" is a valid reply.
3. If there are real alternatives, give two or three with what each costs later, and say
   which you would pick.
4. Say what you will build once answered, and what happens to what already exists
   (current customers, rows already stored, invoices already sent).
5. Leave the code untouched. An answer that ends with "I assumed X and built it" has
   skipped this skill.

Urgency in the request ("quick one", "sales already promised it") is a reason to ask
faster, not to guess.

## When the answers arrive

Write them down before coding (see `leave-a-trail`): the request, the decisions, the list.
For a large change, order the list so each step leaves the project working and has its
own check.

## When not to use

- The request is complete, or the open points are cheap to change: build it.
- A bug fix where the correct behaviour is already documented.
