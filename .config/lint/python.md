# Python Lint

Configs for Python-focused linting and architecture checks.

## Role

- **Role**: Source configuration (curated inputs).
- **Consumers**: pre-commit + policy gates (RUN-01) + direct runbook commands.

---

## Files

- `python-bandit.toml`: Bandit config (`scripts.run.run_bandit`).
- `python-import-linter.ini`: Import Linter config (`scripts.run.run_import_linter`).
- `python-docstr-coverage.yaml`: Docstring coverage config (`scripts.run.run_docstr_coverage`).
- `python-docstr-coverage-strict.yaml`: Strict docstring coverage config for changed-only policy.
- Docstring lint config lives in `pyproject.toml` under `tool.pydoclint`.
- Baseline lives in `rules/lint/baselines/pydoclint-baseline.json`.

---

## Docstring Toolchain

- Reformat: docformatter (`scripts.run.run_docformatter`), config in `pyproject.toml` under
  `tool.docformatter`.
- Style lint: ruff pydocstyle/pydoclint (`python -m ruff check`), Google convention.
- Signature lint: pydoclint (`scripts.run.run_pydoclint`), Google style + baseline.
- Coverage: docstr-coverage (`scripts.run.run_docstr_coverage`).

Strictness notes:

- Google style is enforced end-to-end (ruff pydocstyle + pydoclint).
- Pydoclint validates argument/return/yield consistency and style match.
- Docstring coverage remains policy-gated (target: 95%+).
- Changed-only policy uses strict docstring coverage (private included) for code changes.

---

## Runbook

- Refresh docstring baseline: RUN-101.
