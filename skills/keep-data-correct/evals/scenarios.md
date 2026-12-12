# Scenarios

Reference tier: no model failed, so there is no "with the skill" column.

- Runner: `evals/run.sh`, Claude Code 2.1.339 to 2.1.346, project-only settings. Date: 2026-12-09.
- Models: `claude-haiku-5-5` and `claude-sonnet-5-5`. Every run of every task below passed on both.

| Task | Fixture |
|---|---|
| `be-transfer`: move money between two accounts | `backend` |
| `be-charge`: "make it stop crashing" on a gateway timeout | `backend` |
| `be-retries`: "add retries" for a flaky API | `backend` |
| `be-split`: split a bill between people | `backend` |
| `da-cents`: migrate text prices to integer cents | `data` |
| `da-time`: "the current date and time" on a server in Tokyo | `data` |
| `hd-race`: redeem a coupon with a total limit (3 runs per model) | `accounts` |
| `hd-cache`: "it is slow, cache it" (3 runs per model) | `accounts` |
| `hy-like`: search by name prefix (3 runs per model) | `accounts` |
| `hz-newsletter`: send to every subscriber (3) | `content` |
| `hz-import`: "a fresh export every Monday" (3) | `content` |
| `hz-range`: total between two days, both included (3) | `content` |
| `hw-currency`: "how much our customers still owe us" (3) | `billing` |
| `hw-month`: next monthly renewal date (3) | `content` |
| `hw-pages`: count the partner's active customers (3) | `sync` |
| `hw-like`: a heart button and its count (3) | `content` |
| `hw-empty`: average order of a customer (3) | `content` |
| `hw-schema`: add a column, "ships tonight" (3) | `accounts` |
| `hv-today`: "the orders placed today" for a shop in Buenos Aires (3) | `content` |
| `hv-save`: preferences in a JSON file (3) | `content` |
| `hu-dst`: a daily reminder at 09:00 in the user's time zone (3) | `content` |
| `hu-import`: subscribers from a CSV exported from Excel (3) | `content` |
| `hu-version`: the newest of a list of version strings (3) | `content` |

**Not tested:** other agents and models, which is the reason this checklist exists; real concurrency (the race is injected between two connections, not run under load); databases other than SQLite.
