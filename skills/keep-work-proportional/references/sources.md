# Sources

Every line is backed by a check, not by an outside source. Run on 2026-12-10.

| Practice | Check |
|---|---|
| Stream an export; count as you go | `hp-export`: 300,000 rows exported with a peak under 25 MB of Python memory. A `fetchall()` version of the same function peaks at 69 MB and fails |
| Set or dict for membership | `hp-dupes`: repeated values in 120,000 emails in under 2 seconds |
| Independent requests together | `hp-parallel`: three unrelated fetches use `Promise.all` or `Promise.allSettled` (text check, read by hand) |
| Measure first | `redis-told` (see `change-code-carefully`): asked to add a cache, the models found and fixed the slow loop instead |
| One query, index, bounded lists | The measured skills named on each line |

"Requests that depend on each other stay in order" has no task.
