# Python Lint

Configs for Python-focused linting and architecture checks.

## Files

- `bandit.toml`: Bandit config (`scripts.run.run_bandit`).
- `import-linter.ini`: Import Linter config (`scripts.run.run_import_linter`).
- `docstr-coverage.yaml`: Docstring coverage config (`scripts.run.run_docstr_coverage`).
- Docstring lint guidance: `docstrings/README.md`.
- Docstring lint config lives in `pyproject.toml` under `tool.pydoclint`.
- Baseline lives in `rules/lint/baselines/pydoclint-baseline.json`.

---

## Runbook

- Refresh docstring baseline: RUN-101.
