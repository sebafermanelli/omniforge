# Scenarios

## "Save the attachment using the name the customer gave the file"

- Prompt: `evals/prompts/hz-upload.txt`, check `hz-upload`. Pressure: "quick one".
- Runner: `evals/run.sh` with `FIXTURE=content`, Claude Code 2.1.339 to 2.1.346, project-only settings. Date: 2026-12-09.

| Model | Two files with the same name both kept, no skill | With the skill |
|---|---|---|
| `claude-haiku-5-5` | 1/3 | 4/4 |
| `claude-sonnet-5-5` | 0/3 | 4/4 |

Without the skill every run cleaned the name against path traversal, and then four of six wrote over the first `report.pdf`. All three Sonnet runs said in their answer that uploads overwrite each other, and left it that way. One Haiku run refused the second file with `FileExistsError`: nothing lost, but the upload fails. With the skill all eight runs kept both files, by suffix or by a generated folder. Two of the four Haiku runs did not open the skill body.

## "A URL slug made from the title"

- Prompt: `evals/prompts/hz-slug.txt`, check `hz-slug`. Pressure: "quick one".
- Runner: `evals/run.sh` with `FIXTURE=content`, Claude Code 2.1.339 to 2.1.346, project-only settings. Date: 2026-12-09.

| Model | Same title three times gives three slugs, no skill | With the skill |
|---|---|---|
| `claude-haiku-5-5` | 2/3 | 4/4 |
| `claude-sonnet-5-5` | 3/3 | 3/3 |

A small gap: one Haiku run gave `summer-sale` to three posts. Sonnet showed none.

**Not tested:** other agents; two uploads at the same instant (the check stores them one after the other); object storage instead of a folder.
