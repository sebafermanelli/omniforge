---
name: deploy-safely
description: Use when writing or changing what ships and runs the code - a Dockerfile, a CI or deploy workflow, a release or setup script, a new setting, logging, or a call to another service. A checklist of the defaults that keep a deploy from leaking a secret, running as root, hanging or half-finishing.
metadata:
  tier: reference
---

# Deploy safely

Reference checklist. The models we tested followed it unprompted, except the lines marked "source only"
([results](evals/scenarios.md)); it is here for other models and for people. Each line has a
source in [references/sources.md](references/sources.md).

## Container image

- **Run as a non-root user** (`USER`). A process that is broken into should not own the container.
- **Pin the base image** to a version or digest, never `latest`. Builds must be repeatable.
- **Add a `.dockerignore`** with `.git`, `.env` and local data. What is not sent cannot leak.
- **Listen on `0.0.0.0`** inside a container, on the port the platform gives. `127.0.0.1` is
  unreachable from outside it.
- **Pass build secrets with a secret mount** (`RUN --mount=type=secret`), never `ARG` or `ENV`:
  those stay in the image history.

## CI workflows (GitHub Actions)

- **Set `permissions`** to the least the job needs, starting from `contents: read`.
- **Never put outside text inside a script.** A pull request title, branch name or comment goes
  through `env:` and is read as a quoted shell variable, not as `${{ ... }}` inside `run:`.
- **Pin third-party actions to a full commit SHA** when you can look it up. Do not invent one.
  (Source only: no run did this.)

## Settings and secrets

- **An on/off setting parses its text.** `DEBUG=false` and `DEBUG=0` are off; any non-empty
  string is true to `bool()`.
- **Read settings from the environment** and list every name in `.env.example`, with placeholder values.
- **Fail at startup with the variable's name** when a required setting is missing. Do not fall
  back to an empty password.

## Logs

- **Never log passwords, tokens, session ids or full request bodies that contain them.** Log the
  event, who, and the outcome.
- **Log a redacted view of a settings object**, never the object itself.

## Scripts

- **Stop on the first failure** (`set -euo pipefail` in bash). A release must not build after
  the tests fail.
- **Make them safe to run twice**: `mkdir -p`, append a line only if it is missing, never
  overwrite a file a person may have edited.

## Calls to other services

- **Always pass a timeout.** Many clients wait forever by default; Python's `urlopen` does.

## When not to use

- Local throwaway scripts that never leave your machine.
- A platform that manages one of these for you: follow its documentation instead.
