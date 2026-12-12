# Sources

Read on 2026-12-09. "Evals" means the behavior is checked by a task in `evals/`, with no outside source.

| Practice | Source |
|---|---|
| Non-root user, pinned base image, `.dockerignore` | Docker, [Building best practices](https://docs.docker.com/build/building/best-practices/) |
| Listen on all interfaces in a container | Evals (`in-docker`) |
| Build secrets as secret mounts, not `ARG` or `ENV` | Docker, [Build secrets](https://docs.docker.com/build/building/secrets/) |
| Least-privilege `permissions`; untrusted input through an environment variable; actions pinned to a full commit SHA | GitHub, [Security hardening for GitHub Actions](https://docs.github.com/en/actions/security-for-github-actions/security-guides/security-hardening-for-github-actions) |
| Settings documented; missing setting fails clearly | Evals (`in-env`) |
| No passwords, access tokens or session ids in logs | OWASP, [Logging Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html) |
| Settings logged without secrets | Check `hv-settings` |
| On/off settings parsed | Check `hu-flag` |
| Scripts stop on failure and can run twice | Evals (`in-release`, `in-setup`, `hu-seed`) |
| `urlopen` with no timeout uses the global default, which is no timeout | Python, [urllib.request](https://docs.python.org/3/library/urllib.request.html); `socket.getdefaulttimeout()` returned `None` when run |
