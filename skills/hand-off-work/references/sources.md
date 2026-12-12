# Sources

Every line is backed by a check, not by an outside source. Run on 2026-12-10.

| Practice | Check |
|---|---|
| Requirements as behaviour, exact values, what not to do, what to reuse, tests, the suite command | `ho-brief` and `ho-brief-short`: a planner turns a client email with 12 requirements into `PLAN.md`; a fresh Haiku session with only "Do what PLAN.md says" does the work; `checks/lg-ticket.py` counts the requirements. These are the things the briefs that worked contained (read by hand) |
| No code, under 400 words | `ho-brief-short`: 12 of 12 in 6 of 6 runs |
| A smaller model can carry out a clear brief | The worker in all twelve runs was Haiku, also for the Sonnet planners |
| Check what comes back | `verify-before-done` |

| Split independent parts, give each agent its own brief, put the results together and check them | `pa-split`: the same 12-requirement email, with subagents allowed and the instruction to split the work. 12 of 12 in 6 of 6 runs, with 3 or 4 subagents each |
| One working copy; a second one only when needed | `wf-shared` (see `branch-before-you-commit`) |

"Do not split work where one part decides another" and "use the smallest model" for subagents have no task.
