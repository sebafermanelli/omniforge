---
name: make-rounded-parts-add-up
description: Use when splitting a whole into rounded parts that are shown or stored together - percentages for a chart or report, a bill divided between people, a discount or tax spread over lines, seats or quotas. Requires the rounded parts to add up to the whole exactly (100%, the total in cents), by distributing the rounding remainder instead of rounding each part on its own.
metadata:
  tier: measured
---

# Make rounded parts add up

Three equal shares are 33.33% each. Round each one and the legend says 33 + 33 + 33 = 99.

**Why:** rounding each part alone loses or invents the remainder. A chart that sums to 99%
looks broken, an invoice whose lines do not add up to its total gets disputed, and a bill
split three ways leaves a cent nobody pays. Tests with 25/75 or 50/50 never show it.

## Steps

1. **Work in whole units of the result**: percent points, cents, seats. Use integer
   arithmetic: float remainders break ties wrongly.
2. **Give every part its floor**, then hand out what is left, one unit at a time, to the parts
   with the largest fractional remainder (largest remainder method):

   ```python
   def whole_shares(amounts: dict[str, int], total_units: int = 100) -> dict[str, int]:
       total = sum(amounts.values())
       if total == 0:
           return {}
       shares = {k: v * total_units // total for k, v in amounts.items()}
       remainder = {k: v * total_units % total for k, v in amounts.items()}
       left = total_units - sum(shares.values())
       for k in sorted(amounts, key=lambda k: (-remainder[k], k))[:left]:
           shares[k] += 1
       return shares
   ```
3. **Make ties deterministic** (by name or id, as above), so the same data always gives the
   same split.
4. **Handle the empty whole**: no data returns no parts, not a division by zero.
5. **Money: use integer cents** for the same reason, never floats. See `store-money-exactly`.
6. **Test with thirds and sevenths**, and assert the sum, not only each value.

| Thought | Answer |
|---|---|
| "`round()` on each share is the obvious way" | Obvious and off by one on any split that is not even. |
| "99% is close enough" | The reader does not know it is rounding. They see a total that is wrong. |
| "I'll show one decimal instead" | 33.3 × 3 is 99.9. Same problem, smaller. |

## When not to use

- Parts shown on their own, never next to each other or to their total.
- The exact fractions are kept and only the display is rounded, with a note that totals may
  not add up because of rounding. Say so explicitly in that case.
