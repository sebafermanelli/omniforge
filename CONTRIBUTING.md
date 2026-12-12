# Contributing

1. Read [docs/authoring-guide.md](docs/authoring-guide.md).
2. Open an issue describing the situation and what an agent does wrong in it today. Name the
   agent and the model: a result on a model we cannot run is the most useful thing you can bring.
3. The pull request includes one of these, and a green run of the commands below:
   - **A model failed:** a `measured` skill and its `evals/scenarios.md` with the results
     without and with it.
   - **No model failed:** one line in the `reference` checklist of its area, with its source
     in `references/sources.md`, and the task in `docs/tested-and-dropped.md`.

```bash
python3 -m unittest discover tests
python3 scripts/validate_skills.py
```

If you add or change a fixture, its own tests must pass too: `python3 -m unittest discover tests`
inside `evals/fixtures/<name>/`. CI runs all three.

Content must be original. Do not copy text from other skill libraries.
