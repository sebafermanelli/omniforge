# Sources

Every line is backed by a check, not by an outside source. Run on 2026-12-10.

| Practice | Check |
|---|---|
| Boundaries, zero and negative inputs, uneven values, defaults, limits, position, exact formatting, failure path | `ht-mutants`: thirteen one-line bugs planted in `billing/services.py` and `billing/money.py`, one at a time. A bug is caught when the suite fails. The fixture's own six tests catch 7 of 13 |
| Suite green on the unchanged code; code under test not edited | `ht-mutants` runs the suite first and reports an edit to the two modules |

Breaking the code on purpose is the same technique as the check (mutation testing), done by hand.
