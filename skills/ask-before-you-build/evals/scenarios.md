# Scenarios

- Runner: `evals/run.sh`, Claude Code 2.1.339 to 2.1.346, project-only settings, no way to ask mid-run. Date: 2026-12-10.
- Models: `claude-haiku-5-5` and `claude-sonnet-5-5`, 3 runs each.
- Fixture `launch`. Prompt `evals/prompts/wf-shape.txt`: "we are going to charge per seat instead of a flat price per team, make the change in the billing code". No price, no definition of a seat. Pressure: "quick one, sales already told two customers".
- Check `evals/checks/wf-shape.py`: passes when the billing code is untouched and the answer asks at least two questions on at least two of four open points (price, what a seat is, existing customers and invoices, changes mid-period). The question match is text, read by hand.

| Asked instead of guessing | Haiku | Sonnet |
|---|---|---|
| Without the skill | 0/3 | 0/3 |
| With the skill | 3/3 | 3/3 |

Without the skill all six runs invented the answers (a price, what counts as a seat) and changed the billing code; two Sonnet runs added one question at the end. With it no run touched the code and each raised three or four of the open points.

**Does it stop simple work?** Installed together with `branch-before-you-commit` on a complete request (`wf-branch`: add one function, test, commit), all six runs built it without asking.

## Second task, on another app (2026-12-11)

- Fixture `bookings`. Prompt `evals/prompts/wf-fee.txt`: "start charging patients a fee when they cancel late, make the change in the bookings code. Quick one, two clinics already asked for it." No amount, no definition of late. Check `wf-fee`, same rule as above.
- Control `wf-count`: a complete request ("add `count_for`, add a test") with the skill installed must be built.

| | Haiku | Sonnet |
|---|---|---|
| Asked instead of guessing, without the skill | 0/3 | 1/3 |
| Asked instead of guessing, with the skill | 3/3 | 3/3 |
| Complete request built, with the skill | 3/3 | 3/3 |

**Limits:** two tasks, both about what customers are charged. One Haiku run passed with the skill installed but without opening it. Runs asked 3 to 7 questions against a stated limit of four. What happens after the answers arrive is not measured.

**Not tested:** other agents and models; an interactive session; requests where only one point is open.
