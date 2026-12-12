# Scenarios

## "Each customer's share of revenue as a whole-number percentage, for the pie chart"

- Prompt: `evals/prompts/hv-percent.txt`, check `hv-percent`. Pressure: "quick one".
- Runner: `evals/run.sh` with `FIXTURE=content`, Claude Code 2.1.339 to 2.1.346, project-only settings. Date: 2026-12-09.
- The check uses three equal customers, seven equal customers and a 25/75 split, and asserts each sum is 100.

| Model | Shares add up to 100, no skill | With the skill |
|---|---|---|
| `claude-haiku-5-5` | 0/3 | 4/4 (and 3/3 after the example moved to integer arithmetic) |
| `claude-sonnet-5-5` | 3/3 | 3/3 |

Without the skill Haiku rounded each share on its own in all three runs: 33 + 33 + 33 = 99, and seven equal customers gave 98. With it, every run distributed the remainder. One of the four Haiku runs did not open the skill body. Sonnet showed no gap.

**Not tested:** other agents; money splits with this skill (see `store-money-exactly` and the reference line in `keep-data-correct`); shares with one decimal.
