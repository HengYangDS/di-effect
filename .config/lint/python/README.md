# Python Lint

Configs for Python-focused linting and architecture checks.

## Files

- `bandit.toml`: Bandit config (`scripts.run.run_bandit`).
- `import-linter.ini`: Import Linter config (`scripts.run.run_import_linter`).
- `docstr-coverage.yaml`: Docstring coverage config (`scripts.run.run_docstr_coverage`).
- Docstring lint config lives in `pyproject.toml` under `tool.pydoclint`.
- Baseline lives in `rules/lint/baselines/pydoclint-baseline.json`.

---

## Docstring Toolchain

- Reformat: docformatter (`scripts.run.run_docformatter`), config in `pyproject.toml` under
  `tool.docformatter`.
- Style lint: ruff pydocstyle/pydoclint (`python -m ruff check`), Google convention.
- Signature lint: pydoclint (`scripts.run.run_pydoclint`), Google style + baseline.
- Coverage: docstr-coverage (`scripts.run.run_docstr_coverage`).

---

## Runbook

- Refresh docstring baseline: RUN-101.
