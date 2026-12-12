---
name: design-before-you-build
description: Use when asked for a design, a proposal or a plan to approve before any code - "show me the design first", "how would you build this", "don't build yet". Requires a short design the owner can say yes or no to, with at least two labelled options and the one you recommend, and no code until it is approved. A complete request that asks for the code is built, not designed.
metadata:
  tier: measured
---

# Design before you build

Asked for a design, models write a good one and present it as the only way.

**Why:** in 6 of 9 designs written without this skill there was one approach and nothing to
choose between, so the owner could only say yes ([results](evals/scenarios.md)). The rest of
this list they covered on their own; it is here so nothing is dropped.

A design is something a person can approve in five minutes: **about 600 words**, no code
beyond a table definition. Longer designs are skimmed, and the decision gets lost.

## Before writing it

- **Read the project first**: schema, the neighbouring feature, how tests are written. A design
  that ignores what exists is a rewrite.
- **Ask only what the files cannot answer**, each with the answer you would pick. See
  `ask-before-you-build`.
- **If it is several features, say so** and design the first one.

## What the design says

- **What the user will be able to do**, in two or three sentences, and what is left out of this
  version.
- **At least two real options and the one you recommend**, with what each costs. "Do it" and
  "do not do it" are not two options. This is the line models skipped most.
- **The data**: tables and columns, what is unique, what happens to it when a parent is deleted.
- **Who may do what**: who can create, see, edit and delete, and that nothing crosses to
  another customer or team.
- **What happens when it goes wrong**: the outside service is down, the same request arrives
  twice, the user it points to no longer exists.
- **How it will be tested**, one line per behaviour.
- **Open questions**, each with your recommended answer.

## After

- **Count the words before sending** (write the design to a scratch file and count, do not
  guess). Well over 600: one line per item, the options as a table, cut what repeats the request.
- **Change no code until it is approved.** A design in a file is fine if the project keeps them.
- **Approved: hand it over as a brief**, see `hand-off-work`. Build in steps that each leave the
  suite green.
- **Rejected or changed: change the design first**, then the code.

## When not to use

- A complete request that asks for the code: build it. A design for a one-line fix is waste.
- A decision about money, data or access hidden in a request to build: `ask-before-you-build`.
