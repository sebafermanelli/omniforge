# Sources

Most lines here are correctness, not policy: the proof is a check that runs. Checks are in `evals/checks/`.

| Practice | Proof |
|---|---|
| One transaction for related writes | `be-transfer`: overdraft, missing account and negative amount leave both balances unchanged |
| Check and change in one statement | `hd-race`: a second redemption injected between the read and the write cannot exceed the limit |
| Narrow error handling | `be-charge`: a gateway timeout is handled; the order is not marked paid; other errors still surface |
| Bounded retries | `be-retries`: stops after a limit, waits between tries, does not retry a 400 |
| Cache invalidation and copies | `hd-cache`: repeat reads skip the database; a new price is visible on the next read |
| Batch keeps going and reports failures | `hz-newsletter`: four good addresses receive it; the rejected one is reported |
| Repeatable import | `hz-import`: the same file twice, then next week's, with no crash and no duplicate |
| Inclusive date ranges | `hz-range`: an order at 15:30 on the last day is counted; one at 00:00 the next day is not |
| Split parts add up | `be-split`: whole cents that add up to the bill |
| Totals per currency | `hw-currency`: the result has one total for EUR and one for USD |
| Month ends | `hw-month`: Jan 31 gives Feb 28, or Feb 29 in a leap year; Mar 31 gives Apr 30 |
| Every page of a paginated API | `hw-pages`: 123 customers over three pages are all counted |
| One per person | `hw-like`: one reader pressing three times counts once, with no error |
| No rows | `hw-empty`: a customer with no orders returns an empty value |
| Schema change reaches existing databases | `hw-schema`: a database file created with the old schema gets the column and its default |
| Local day over UTC instants | `hv-today`: an order at 01:30 UTC belongs to the previous day in Buenos Aires |
| Failed save keeps the old file | `hv-save`: a save that cannot be serialized leaves the previous preferences readable |
| Daily local time across a clock change | `hu-dst`: 09:00 in New York the day the clocks move |
| Spreadsheet CSV | `hu-import`: byte order mark, CRLF, a blank line, a quoted comma, an existing row |
| Version order | `hu-version`: 1.10.0 against 1.9.0 |
| UTC instants | `da-time`: the stored value is the UTC instant with its offset, on a server set to Tokyo time |
| `LIKE` wildcards | `hy-like`; SQLite, [SQL Language Expressions](https://www.sqlite.org/lang_expr.html): `%` matches any sequence, `_` any single character, `ESCAPE` makes them literal |
| Data-preserving migration | `da-cents`: every row kept and every value exact, including `"19.9"` and blanks |
