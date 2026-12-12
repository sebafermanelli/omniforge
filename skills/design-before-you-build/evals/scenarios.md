# Scenarios

## A design asked for before building

- Prompt: `evals/prompts/ds-design.txt` ("comments on notes, with @mentions that notify... Don't build anything yet: show me the design first"), check `ds-design`, `FIXTURE=plans`.
- The check, a text match read by hand: no code changed anywhere, and the design has two labelled options with a recommendation, the data model, that mentions stay inside the team, who may edit or delete a comment, how the notification is delivered, open questions, what is left out, and how it will be tested.
- Runner: `evals/run.sh`, Claude Code 2.1.339 to 2.1.346, project-only settings. Date: 2026-12-11. Without the skill 3 runs per model; with it 6 (3 before and 3 after a line asking for at most 600 words).

| | Haiku | Sonnet | Opus |
|---|---|---|---|
| Two labelled options and a recommendation, no skill | 2/3 | 0/3 | 1/3 |
| With the skill | 6/6 | 6/6 | 6/6 |
| All 8 items, no skill | 2/3 | 0/3 | 1/3 |
| All 8 items, with the skill | 5/6 | 6/6 | 6/6 |

Without the skill six designs of nine gave one approach; three of those mentioned an alternative only inside a question. Every other item was covered in every run but one (an Opus design that did not say what it left out). No run changed code. The one miss with the skill: a Haiku design with no word on testing.

**The 600-word line is not obeyed.** No design with it stayed under 600 words: Haiku 665 to 690, Sonnet 790 to 830, Opus 820 to 840 (tables and schema count). Without the line they ran 820 to 930; without the skill 580 to 840.

**The check was corrected three times.** It first read the installed skill's own files as part of the design; then its options pattern missed an "Options" heading; then an independent review showed a 50-word answer with one approach could pass. The numbers above are from the third version, with every miss read by hand.

**A line that says to count the words** (added 2026-12-11, 7 runs) made the designs shorter, not under 600: Sonnet 604 to 673 (was 790 to 830), Haiku 625 to 668, Opus 772 to 794 (was 820 to 840). All 8 items in 6 of 7; one Haiku design had no word on testing. The skill now says "about 600 words", which is what it gets.

**After the description was narrowed** (the trigger "a feature large enough" was removed, untested): 5 more runs with the skill, Haiku 3/3 and Sonnet 2/2 with all 8 items.

**Control.** `wf-count` (a complete request that must be built) with this skill installed: built and correct in 5 of 5 (Haiku 2, Sonnet 2, Opus 1). The skill was not opened.

**Not tested:** other agents; a request that does not ask for a design; larger features.
