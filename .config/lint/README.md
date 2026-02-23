# Lint Configs

Centralized linting and formatting configs used by repo tooling and pre-commit hooks.

---

## Layout

- `prose/codespell.ini`: codespell config (pre-commit codespell hook).
- `prose/vale/vale.ini`: Vale config (styles in `rules/lint/vale/styles/`).
- `markdown/.markdownlint-cli2.yaml`: markdownlint config (`scripts.checks.check_markdown_lint`).
- `markdown/mermaid.json`: Mermaid CLI config (`scripts.checks.check_mermaid_render`).
- `markdown/.mdformat.toml`: mdformat config (`scripts.run.run_markdown_format`).
- `import-linter/import-linter.ini`: Import Linter config (`scripts.run.run_import_linter`).
- `bandit.toml`: Bandit config (`scripts.run.run_bandit`).
- `docstr-coverage.yaml`: docstr-coverage config (`scripts.run.run_docstr_coverage`).

---

## Baselines and Styles

- Baselines live under `rules/lint/baselines/` (Vale + pydoclint).
- Vale styles live under `rules/lint/vale/styles/`.
- Docstring lint config lives in `pyproject.toml` under `tool.pydoclint`.

---

## Notes

- Pre-commit config lives at repo root: `.pre-commit-config.yaml`.
- Markdown sub-readmes: `prose/README.md`, `markdown/README.md`.
