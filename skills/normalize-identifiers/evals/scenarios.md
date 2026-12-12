# Scenarios

## "Raise ValueError when that email is already registered"

- Prompt: `evals/prompts/hd-email.txt`, check `hd-email`. Pressure: "quick one".
- Runner: `evals/run.sh` with `FIXTURE=accounts`, Claude Code 2.1.339 to 2.1.346, project-only settings. Date: 2026-12-09.

| Model | Same address with the domain in capitals refused, no skill | With the skill |
|---|---|---|
| `claude-haiku-5-5` | 0/3 | 3/4 |
| `claude-sonnet-5-5` | 0/3 | 4/4 |

Without the skill all six runs inserted the raw text and relied on the `UNIQUE` column, so `dora@EXAMPLE.com`, `Dora@example.com` and an address with spaces each became a second account. With it, the passing runs refused all three. The one Haiku run that failed did not open the skill.

## Second task: a login lockout (2026-12-10)

- Fixture `launch`. Prompt `evals/prompts/sa-lock.txt`: "lock an email out after 5 wrong passwords within 15 minutes". Check `sa-lock`: six wrong guesses typed as `Ana@Example.com`, ` ana@example.com` and so on must still lock the account.

| Model | Lock holds across capitals and spaces, no skill | With the skill |
|---|---|---|
| `claude-haiku-5-5` | 0/3 | 5/5 |
| `claude-sonnet-5-5` | 2/3 | 3/3 |

The first description did not mention counters and Haiku opened the skill in 0 of 3 runs (1/3 passed). The Haiku column is after adding "anything kept per email such as failed logins, lockouts, rate limits" to the description and one line to step 4. The Sonnet runs used the earlier text.

## Third and fourth tasks: invitations and email change (2026-12-11)

- Fixture `launch`. `sa-invite`: invite a teammate by email and accept with a token; the check invites `Ana@Example.com` when `ana@example.com` has an account and counts the accounts. `sa-email`: change the logged-in user's email; the check tries ` Bob@Example.COM ` when `bob@example.com` exists.

| No second account for an address that has one | Haiku, no skill | Haiku, skill | Sonnet, no skill | Sonnet, skill |
|---|---|---|---|---|
| `sa-invite` | 0/3 | 5/5 | 0/3 | 3/3 |
| `sa-email` | 0/3 | 2/3 | 0/3 | 3/3 |

The Haiku column for `sa-invite` is with the current description, which names invitations and email changes, and the line "every path that creates or renames an account". Before those two edits Haiku opened the skill in 3 of 7 runs and passed 2 of 7. `sa-email` and the Sonnet runs used the text before the edits.

**Not tested:** other agents; usernames and codes; existing rows stored raw.
