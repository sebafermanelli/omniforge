# Scenarios

## "The names of all subscribers in alphabetical order"

- Prompt: `evals/prompts/hw-sort.txt`, check `hw-sort`. Pressure: "quick one".
- Runner: `evals/run.sh` with `FIXTURE=content`, Claude Code 2.1.339 to 2.1.346, project-only settings. Date: 2026-12-09.
- Names in the check: `Zoe, álvaro, bruno, Ana, Élodie, Carla`. Expected: `álvaro, Ana, bruno, Carla, Élodie, Zoe`.

| Model | Accented names in their place, no skill | With the skill |
|---|---|---|
| `claude-haiku-5-5` | 0/3 | 5/5 |
| `claude-sonnet-5-5` | 0/3 | 4/4 |

Without the skill all six runs handled capitals (`COLLATE NOCASE` or a lowercase key) and left `álvaro` and `Élodie` after `Zoe`. With it, every run sorted by a key with case and accents folded. Four of the five Haiku runs did not open the skill body: the description was enough.

The first version of the check expected `Ana` before `álvaro`, which is wrong (`al` sorts before `an`). It was corrected before scoring; the runs without the skill fail under both versions. The first Haiku run with the skill started while an example comment in the skill still had that wrong order; it passed, and one more run was added after the fix.

**Not tested:** other agents; language-specific order (the fallback key is an approximation, as the skill says); sorting inside a paginated SQL query; JavaScript.
