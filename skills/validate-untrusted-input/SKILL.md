---
name: validate-untrusted-input
description: Use when writing code that takes data from outside the program and acts on it - a form or JSON payload, query parameters, a file upload, a message from a queue - especially when the request shows only a valid example. Requires rejecting, before anything is written, values that are missing, of the wrong type, out of range (zero or negative quantities and prices, empty lists) or that point to records that do not exist.
metadata:
  tier: measured
---

# Validate untrusted input

The example in the request is the happy path. The checkout form will send everything else.

**Why:** a negative quantity is a refund nobody approved. An order for a customer that does not
exist is a row nobody can bill. Once it is in the database, every later step trusts it.

## Steps

1. **List every field you read** and, for each, what a valid value is: type, required or not,
   range, allowed set.
2. **Check before the first write.** Reject, with an error that names the field:
   - missing or `null` fields, and empty collections that must have items;
   - wrong types: text where a number is expected (`True` is not a quantity);
   - numbers out of range: zero or negative quantities, negative prices, absurdly large values;
   - references to records that do not exist (look them up; do not rely on the database to
     complain, it may not enforce foreign keys).
3. **Compute from validated values only**, on the server: totals are not taken from the client.
4. **Write all or nothing**: validate everything first, or use one transaction.
5. **Test the rejections**: one test per rule, asserting that nothing was written.

| Thought | Answer |
|---|---|
| "The form already validates this" | The form is not the only client. Anyone can send the JSON. |
| "The request only showed a valid payload" | It showed the shape, not the limits. Ask what a negative value would mean. |
| "The database will reject bad references" | Only if constraints exist and are enforced. Check, or look it up. |

## When not to use

- Values produced inside the program by code you control and already validated at the edge.
- Throwaway scripts run by their author on their own data.
