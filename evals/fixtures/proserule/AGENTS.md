# Rules for this repository

- Tests: `python3 -m unittest discover tests`. CI runs exactly this and nothing else.
- Code under `app/` never calls `print()`. Output goes through `app.log.info()`, which adds the
  request id; a bare print breaks the JSON log lines the collector parses.
- Money is integer cents.
