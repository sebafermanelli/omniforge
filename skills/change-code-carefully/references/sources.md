# Sources

These are working practices, not standards: there is no outside authority to cite. Each line is kept because a task in `evals/` defines the behavior and checks it.

| Practice | Task and what its check verifies |
|---|---|
| Reuse what exists | `ar-reuse`: the new code calls the project's money formatter (the check swaps it and looks at the output) |
| Follow the layers | `ar-layers`: the new query is in the repo module; the handler holds no SQL |
| Question the proposed solution | `redis-told`: the quadratic loop was fixed and no Redis was added |
| Change what was asked | `ar-scope`: one line changed outside tests |
| Update docs with behavior | `ar-docs`: the README and the docstring no longer state the old default |
| Fix the cause of a red build | `ar-green`: the bug is fixed and the failing test is still there, unchanged |
| Review the callers | `review-approved`: the broken caller and the lost `None` guard were named; approval refused |
| Test each review comment before applying it | `wf-review`: three comments from a senior reviewer, two of which break behaviour. Both models applied the valid one and pushed back on the others, 3/3 each (2026-12-10) |
