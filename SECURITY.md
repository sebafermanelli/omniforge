# Security

## What can go wrong here

omniforge is text that an agent reads, plus a few scripts: the git hooks in
`skills/keep-secrets-out-of-code/hooks/`, the validator in
`skills/design-tokens-first/scripts/`, and the eval runner in `evals/`. A problem worth
reporting is one of these:

- A skill tells an agent to do something unsafe: weaken a check, expose a secret, run a
  destructive command without a backup or a confirmation.
- A hook or script can be made to run something the user did not ask for, or lets a secret
  through that it says it stops.
- A fixture or a check contains a real credential. The keys in `evals/` are fakes planted on
  purpose and listed in `.gitleaksignore`.

## Reporting

Use **Security → Report a vulnerability** on this repository (GitHub's private reporting).
Do not open a public issue for something that can be exploited. Say which file, what an agent
or a user would have to do, and what happens.

A skill that gives advice you think is wrong, with no way to exploit it, is a normal issue.

## Scope of `attack-your-own-app`

That skill is for an app you own, on a local or test copy. It is not for systems you have no
permission to test, and nothing in this repository targets a third party.
