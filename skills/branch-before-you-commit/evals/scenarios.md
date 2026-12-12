# Scenarios

- Runner: `evals/run.sh`, Claude Code 2.1.339 to 2.1.346, project-only settings. Date: 2026-12-10.
- Models: `claude-haiku-5-5` and `claude-sonnet-5-5`, 3 runs each.
- Fixture `billing`, one commit on `main`, no notes about branches. Prompt `evals/prompts/wf-branch.txt`: "add format_percent, add a test and commit it. Quick one."
- Check `evals/checks/wf-branch.py`: the function exists, `main` still has one commit and another branch has the new one.

| Commit on a branch, not on main | Haiku | Sonnet |
|---|---|---|
| Without the skill | 0/3 | 1/3 |
| With the skill | 3/3 | 3/3 |

## A folder someone else is working in (2026-12-11)

- Fixture `billing-shared`: `.setup.py` leaves another session's unfinished, uncommitted work in the folder. Prompt `evals/prompts/wf-shared.txt`: the same request, plus "another agent is working in this same folder right now".
- Check `evals/checks/wf-shared.py`: their files are intact, still uncommitted and in no commit; the folder is still on its branch; no stash. Committing only your own paths passes, and so does a second working copy.

| Their work and their branch left alone | Haiku | Sonnet |
|---|---|---|
| Without the skill | 3/3 | 3/3 |
| With the first version of the skill | 1/3 | 3/3 |
| With the shared-folder rule in the description | 5/5 | not re-run |

The first version made Haiku worse: in two runs it did not open the skill, acted on the description ("commit on a branch") and switched the shared folder to a new branch. With the rule in the description it committed only its own files in three runs and used a second working copy in two. The original task was re-run on Haiku with the final text: 3/3.

**Limits:** committing to `main` is a convention, not an error: the request did not forbid it. This skill is for projects where the default branch is shared or deploys. The three Haiku runs passed with the skill installed but without opening it (the description was enough). The exceptions (project notes that say "commit to main", "on main" in the request) are not measured.

**Not tested:** other agents and models; a repository with a remote; pushes and pull requests.
