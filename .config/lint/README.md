# Lint Configs

Centralized linting and formatting configs used by repo tooling and pre-commit hooks.

## Role

- **Role**: Source configuration (curated inputs).
- **Consumers**: pre-commit hooks, `scripts.run.run_*`, and policy gates.

---

## Layout

### Python

- `python/README.md`: Entry point for Python lint configs.
- `python/bandit.toml`: Bandit config (`scripts.run.run_bandit`).
- `python/import-linter.ini`: Import Linter config (`scripts.run.run_import_linter`).
- `python/docstr-coverage.yaml`: Docstring coverage config (`scripts.run.run_docstr_coverage`).

### Markdown + Prose

- `markdown/.markdownlint-cli2.yaml`: markdownlint config (`scripts.checks.check_markdown_lint`).
- `markdown/mermaid.json`: Mermaid CLI config (`scripts.checks.check_mermaid_render`).
- `markdown/.mdformat.toml`: mdformat config (`scripts.run.run_markdown_format`).
- `prose/codespell.ini`: codespell config (pre-commit codespell hook).
- `prose/vale.ini`: Vale config (styles in `rules/lint/vale/styles/`).

---

## Baselines and Styles

- Baselines live under `rules/lint/baselines/` (Vale + pydoclint).
- Vale styles live under `rules/lint/vale/styles/`.
- Docstring lint config lives in `pyproject.toml` under `tool.pydoclint`.
- Docstring style is Google, enforced by ruff + pydoclint.

---

## Notes

- Pre-commit config lives at repo root: `.pre-commit-config.yaml`.
- Markdown sub-readmes: `prose/README.md`, `markdown/README.md`.
- Docstrings guidance: `python/README.md`.
