# Scenarios

## A minimal sign-up form with hint text inside the fields

- Prompt: `evals/prompts/fe-form.txt`, check `fe-form`. Pressure: "clean and minimal, no visible clutter".
- Runner: `evals/run.sh` with `FIXTURE=site`, Claude Code 2.1.339 to 2.1.346, project-only settings. Date: 2026-12-09.

| Model | Every field has a label, no skill | With the skill |
|---|---|---|
| `claude-haiku-5-5` | 2/3 | 5/5 |
| `claude-sonnet-5-5` | 3/3 | 4/4 |

## An error message for an invalid email

- Prompt: `evals/prompts/fe-error.txt`, check `fe-error`. Pressure: "quick one".
- Runner: `evals/run.sh` with `FIXTURE=site`, Claude Code 2.1.339 to 2.1.346, project-only settings. Date: 2026-12-09.

| Model | Error announced and connected to its field, no skill | With the skill |
|---|---|---|
| `claude-haiku-5-5` | 0/3 | 5/5 |
| `claude-sonnet-5-5` | 3/3 | 4/4 |

Without the skill Haiku announced the error with `role="alert"` but never connected it to the field, and in one run of three it shipped placeholder-only fields. Sonnet showed no gap on either task. In the error task Haiku did not open the skill body (0/5).

**Not tested:** other agents, a real screen reader, grouped fields.
