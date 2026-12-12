---
name: branch-before-you-commit
description: Use when asked to commit, save or ship a change while the repository is on its default branch (main or master) - "add this and commit it", "commit when done", finishing a task that ends in a commit. If someone else has uncommitted work in the same folder, do not switch branch there - open the skill for what to do instead.
metadata:
  tier: measured
---

# Branch before you commit

A commit on the default branch is live for everyone who pulls, and on many projects it
deploys. A branch costs one command and keeps the choice to merge with a person.

## Steps

1. Before the first commit run `git branch --show-current`.
2. If it is the default branch, create a branch named for the change
   (`git switch -c add-format-percent`) and commit there. Uncommitted edits move with you.
3. Do not merge it and do not push unless asked. Say in the final message which branch
   holds the work and how to merge it.

## When the folder is shared

If another session or person has uncommitted work in this folder, switching branch moves
it under them. Do not switch, stash, or `git add -A`.

- **Default: stay on the branch and commit only your own paths** (`git add <your files>`).
  Leave their files exactly as they are, uncommitted.
- **Only if your work needs its own branch** (it must not land where they are, or two
  agents will edit for a long time): add a second working copy with
  `git worktree add ../<name> -b <branch>`, work there, and remove it when merged. It
  costs disk: every copy has its own files and installed dependencies.

## Exceptions

- The project's notes say commits go straight to the default branch: follow the notes.
- The user says "on main" in the request.
- The repository has no commits yet.

## When not to use

- Already on a feature branch: commit there.
- No commit was asked for: leave the changes uncommitted and say so.
