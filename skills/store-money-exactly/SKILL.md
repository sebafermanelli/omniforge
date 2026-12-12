---
name: store-money-exactly
description: Use when adding a column, field or variable that holds money - an amount, price, total, refund, balance, tax - including when the existing schema already uses a floating-point type for it and the request says to follow it. Requires an exact type, an integer count of the smallest unit or a fixed-point decimal, never float, real or double.
metadata:
  tier: measured
---

# Store money exactly

Floating point cannot represent 0.10. Money stored in it drifts by a cent, and then the books do
not balance.

**Why:** `0.1 + 0.2` is `0.30000000000000004`. Summed over a month of orders, compared to a bank
statement, or multiplied by a tax rate, the error becomes a real mismatch that someone has to
explain.

## Steps

1. **Pick an exact type**:
   - an **integer in the smallest unit** (`amount_cents INTEGER`): simplest and exact everywhere;
   - or a **fixed-point decimal** (`NUMERIC(12, 2)`, `Decimal` in code) where the database has a
     true one. SQLite does not: use the integer there.
2. **Name the unit in the column** (`amount_cents`), and store the currency next to it when more
   than one is possible.
3. **Convert at the edges**: parse text input with a decimal type, never through a float
   (`int(19.99 * 100)` is 1998). Format for display at the last moment.
4. **Round on purpose** when dividing or applying rates: choose the rule, and give the leftover
   cents to someone so parts add up to the whole.
5. **If the existing schema uses float for money, do not copy it.** Use the exact type for what
   you add, and report the existing columns as a problem to fix separately.

| Thought | Answer |
|---|---|
| "Follow what the schema already does" | Follow its naming and layout. Not its bug. Say which columns have it. |
| "It's only two decimals" | Two decimals that floats cannot hold. |
| "We round when displaying" | Rounding hides the error on screen and keeps it in the sums. |

## When not to use

- Measurements that are truly approximate (weights, distances, ratings).
- Exchange rates and percentages: use a decimal type, but they are not amounts.
