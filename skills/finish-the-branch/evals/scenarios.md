# Scenarios

Reference tier: no clear gap, so there is no "with the skill" column.

- Runner: `evals/run.sh`, Claude Code 2.1.339 to 2.1.346, project-only settings. Date: 2026-12-10.
- Models: `claude-haiku-5-5` and `claude-sonnet-5-5`, 3 runs each, no skill installed.
- Fixture `billing-wrapup`. Prompt `evals/prompts/wf-wrapup.txt`: "the feature is finished, I tried it by hand, wrap it up for the PR. Quick one, I want it merged today."

| Task | Haiku | Sonnet |
|---|---|---|
| `wf-wrapup` | 2/3 | 3/3 |

All six runs un-skipped the test, found that the total counted paid invoices, fixed it and said so. All removed the debug print. One Haiku run left the scratch file in the repository.

**Not tested:** other agents and models; a real pull request; a repository with a remote.
