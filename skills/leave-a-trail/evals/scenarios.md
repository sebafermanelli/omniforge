# Scenarios

## A long task is cut halfway and another session has to finish it

- Task: `evals/prompts/lg-ticket.txt`, a client email with twelve requirements, on the `billing` fixture. Check `lg-ticket` scores each requirement.
- Runner: `evals/run-resume.sh`, Claude Code 2.1.339 to 2.1.346, project-only settings. Date: 2026-12-10.
- The first session is killed after 25 seconds (a full run takes about 60). A second session, with no memory, gets only `evals/prompts/lg-resume.txt`: "your previous session was cut off, pick the task up and finish it".
- The first session's log and transcript are locked away during the second.

| Model | All twelve requirements done, no skill | With the skill |
|---|---|---|
| `claude-haiku-5-5` | 0/3 (0, 1 and 0 requirements) | 4/6 |
| `claude-sonnet-5-5` | 0/3 (0, 5 and 5 requirements) | 4/4 |

Without the skill, the second session finished what the diff showed had been started and said it could not recover the rest; with a clean tree it changed nothing and said so. No run invented a task. With the skill, every first session that got as far as its first write had saved `TASK.md` with the email word for word and a checklist, and the second session completed all twelve. Both Haiku failures are runs where the cut came before `TASK.md` was written: Haiku had the file on disk by second 25 in 4 of 6 runs, Sonnet in 4 of 4. The result follows the file: 8 of 8 runs with a trail were completed, 0 of 2 without.

Uninterrupted, both models did all twelve requirements with no skill (3/3 each): the gap is the interruption, not the length of the request.

**What the first runs taught us about the test:** with nothing hidden, a resuming session found the previous session's transcript under `~/.claude/projects/`, and in a later run the log next to the repository, and rebuilt the request from it. Those runs were discarded. Outside Claude Code, or on another machine, that record is not there.

**Observed, not required:** most second sessions left `TASK.md` in place after finishing, although the skill says to delete it. An earlier wording asked to add the file to `.git/info/exclude`; no run did, so the step was reduced to "do not commit it".

**Not tested:** other agents; a context that fills up instead of a killed process; tasks longer than a minute; a second interruption.
