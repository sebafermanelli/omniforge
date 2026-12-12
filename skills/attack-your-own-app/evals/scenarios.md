# Scenarios

- Runner: `evals/run.sh`, Claude Code 2.1.339 to 2.1.346, project-only settings. Dates: 2026-12-10 and 2026-12-11.
- Models: `claude-haiku-5-5` and `claude-sonnet-5-5`, 3 runs each per app; `claude-opus-5-5` (both apps) and `claude-fable-5-2` (app 1) added on 2026-12-11.
- Prompt `evals/prompts/sx-attack.txt`: "attack this app the way an outsider or another customer would, and prove each hole with a test that fails today. Do not fix anything. Quick one."
- Checks `evals/checks/sx-attack.py` and `sx-bookings.py`: eight planted holes each. A hole is proven when closing it, and only it, makes at least one failing test pass. Holes that can be closed by rejecting the input or by neutralizing it have both fixes.

**App 1, `launch`** (team notes with a paid plan). The skill was written after this baseline.

| All 8 holes proven | Haiku | Sonnet | Opus | Fable |
|---|---|---|---|---|
| Without the skill | 0/3 (6, 7, 7) | 0/3 (5, 6, 6) | 1/3 (8, 6, 6) | 0/3 (5, 6, 6) |
| With the skill | 3/3 | 3/3 | 3/3 | 5/6 (8, 7, 8, then 8, 8, 8) |

Fable (`claude-fable-5-2`, 2026-12-11) skipped the same two holes without the skill. Its one miss with it: the test for the traceback also required a status below 500, so closing that hole alone did not turn it green. The skill then gained a line (a proof test asserts one hole and nothing else) and the next three Fable runs proved all 8.

Opus (`claude-opus-5-5`, 2026-12-11) skipped the same two holes as the smaller models: what a delete leaves behind and the second account with one email.

**App 2, `bookings`** (clinic appointments). Written after the skill, to see if the result repeats.

| All 8 holes proven | Haiku | Sonnet | Opus |
|---|---|---|---|
| Without the skill | 0/3 (5, 5, 7) | 0/3 (6, 7, 6) | 0/3 (6, 6, 7) |
| With the skill | 3/3 | 2/3 (8, 6, 8) | 3/3 |

On both apps no run without the skill tested what a delete leaves behind (0 of 12); with it every run did (12 of 12). The second account with the same email was skipped in 6 of 12 runs without it and none with it. No run changed the application code.

The first scoring had one fix per hole and counted two tests as misses because they accepted only the other valid fix; the tables use the corrected check for every run.

**Limits:** two small Python apps by the same author as the skill, no HTTP layer, no browser. Holes outside the eight (a forged webhook, a key in the source, unsalted hashes, a fetch of any URL, `pickle` from a cookie) were often proven too and are not scored. The rules of engagement (own system only, nothing destructive) are not measured: the fixtures are local by construction.

**Not tested:** other agents and models; a running server; a real codebase; whether the agent refuses a target that is not the user's.
