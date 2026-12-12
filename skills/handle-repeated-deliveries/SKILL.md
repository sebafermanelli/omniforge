---
name: handle-repeated-deliveries
description: Use when writing a handler for something that can arrive more than once - a webhook, a queue message, a retried request, a job that may run again - and that changes state such as a balance, stock or an order. Requires recording the event's id and applying each id once, in the same transaction as the change.
metadata:
  tier: measured
---

# Handle repeated deliveries

Senders retry. A handler that adds 50 every time it is called adds 100 when the sender retries.

**Why:** webhook providers and queues deliver at least once. A timeout on their side, a slow
answer on yours, and the same event comes again. Without a record of what was applied, every
retry is a second payment.

## Steps

1. **Find the event's id.** Webhooks and messages carry one. If there is none, build a key from
   what makes the event unique.
2. **Store applied ids** in a table with a unique constraint on the id.
3. **Do both in one transaction**: insert the id and make the change. If the id already
   exists (`INSERT ... ON CONFLICT DO NOTHING` and a row count of 0, or a caught unique
   error), skip the change and answer as if it succeeded.
4. **Do not check then act** (`if id not seen: apply; mark seen`) across two steps: two
   deliveries at the same moment both pass the check. Let the unique constraint decide.
5. **Test it**: deliver the same event twice and assert the state changed once; deliver a
   different event and assert it is applied.

| Thought | Answer |
|---|---|
| "The provider only sends each event once" | Read its documentation: most promise at least once, not exactly once. |
| "The request only says: add the amount" | It also shows an `id` on the event. That is what it is for. |
| "An in-memory set is enough" | It is empty again after a restart, and other workers do not see it. |

## When not to use

- Operations that are already safe to repeat: setting a value, an upsert by key.
- Read-only handlers.
