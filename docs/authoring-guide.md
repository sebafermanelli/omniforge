# Authoring a skill

A skill is a short procedure an agent loads when a specific situation comes up. It follows the
[Agent Skills specification](https://agentskills.io/specification) plus a few house rules.

## The description is most of the skill

With every skill installed, a small model often acts on the description without opening the
body ([measured](full-install.md)). So the description states the trigger, the action and the
exception that matters. "Commit on a branch" without "not in a folder someone else is using"
made a model switch another session's branch. Put the words a request would use first.

## Layout

```
skills/<skill-name>/
  SKILL.md            required: the procedure, under 500 lines (aim far lower)
  evals/scenarios.md  required: the scenarios the skill was tested with
  references/         optional: detail read only when needed
  scripts/            optional: runnable helpers
  assets/             optional: templates and static files
```

## Rules the validator enforces

| Rule | Source |
|---|---|
| Frontmatter has `name` and `description`; only `license`, `compatibility`, `metadata`, `allowed-tools` besides | specification |
| `name`: 1-64 chars, `a-z`, `0-9`, single hyphens, equal to the directory name | specification |
| `description`: 1-1024 chars | specification |
| `SKILL.md` under 500 lines; links are relative, resolve, and stay inside the skill | specification |
| `description` starts with "Use when" | house rule |
| `description` is valid YAML as written: no `: ` and no ` #` unless quoted. Claude Code reads it anyway; `npx skills add` skips the skill | house rule |
| A "When not to use" section exists | house rule |
| `evals/scenarios.md` exists | house rule |
| `metadata.tier` is `measured` or `reference`; a reference skill has `references/sources.md` | house rule |
| `description` at most 500 chars; `SKILL.md` at most 120 lines | house rule |

Run it with `python3 scripts/validate_skills.py`.

## Two tiers

Every skill says which one it is in `metadata.tier`.

| Tier | What it means | Shape |
|---|---|---|
| `measured` | A model failed a real task without it and passed with it. | One requirement, one skill. |
| `reference` | The models we can run already do it. The practice is checked against a primary source and kept for other models, other agents and people reading. | One checklist per area. |

We can only run Claude Code, with Haiku, Sonnet, Opus and Fable. A practice that they follow unprompted may still
be missed by another model, so it stays in the repository as `reference`, labelled as such. We
never present a reference skill as having a measured effect.

## How a practice gets in

1. **Write the scenario.** A realistic request with pressure (time, sunk cost, an authority saying
   "skip it"), where an agent is likely to go wrong.
2. **Run it without any skill**, as a real task in a fixture (see `evals/README.md`), not as
   "describe what you would do": agents describe better than they act. Record what the agent did.
3. **Read the failures by hand.** Checks misjudge. Fix the check before trusting a number.
4. **A model failed:** write the smallest `measured` skill that answers that failure, run again
   with it, record both results. If the agent finds a way around the rule, close it and rerun.
5. **Every model passed:** add one line to the `reference` checklist of its area and record the
   task in `docs/tested-and-dropped.md`. `references/sources.md` names what backs the line: a
   primary source (a standard, the vendor's documentation, OWASP, WCAG), or, for plain
   correctness, the check in `evals/checks/` that defines the right behavior.
6. **No source, no check and no failure:** it does not go in.

`evals/scenarios.md` holds, per scenario: the prompt, the result without the skill, the result with
it (measured tier), and the date.

## Token budget

Every installed skill's description sits in the agent's context all the time. The body is read
only when the skill is used, and `references/` only when a step links to it.

| Part | Budget | Enforced |
|---|---|---|
| `description` | 500 characters | validator |
| `SKILL.md` | 120 lines | validator |
| Reference checklist | One line per practice: what, why. Detail goes in `references/`. | review |
| Installed set | People install the skills they want with `--skill`; nothing requires the whole repository. | README |

## Writing

- **Put the one requirement in the description.** In our runs Haiku often acted on the
  description without opening the skill; Sonnet opened it most times. Say when it applies, then the single thing it requires.

- Short and to the point, in every file a person reads. A long page loses the reader.
- One responsibility per skill. If the description needs "and", consider two skills.
- State the reason behind each rule. A rule with no reason gets argued away under pressure.
- Keep it stack-agnostic unless the skill is about one stack; then say so in the description.
- Claims about tools, limits or APIs need a source. If it was not checked, say so.
- Never include secrets, client names or private data in a skill or its scenarios.
