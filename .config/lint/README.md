# Lint Configs

This folder centralizes linting and formatting configs used by repo tooling and pre-commit hooks.

---

## Layout

- `prose/codespell.ini`: codespell config (pre-commit codespell hook).
- `prose/vale/vale.ini`: Vale config (prose lint; styles live under `rules/lint/vale/styles/`).
- `markdown/.markdownlint-cli2.yaml`: markdownlint config (scripts.checks.check_markdown_lint).
- `markdown/mermaid.json`: Mermaid CLI config (scripts.checks.check_mermaid_render).
- `markdown/.mdformat.toml`: mdformat config (scripts.run.run_markdown_format).
- `import-linter/import-linter.ini`: Import Linter config (scripts.run.run_import_linter).
- `bandit.toml`: Bandit config (scripts.run.run_bandit).
- `docstr-coverage.yaml`: docstr-coverage config (scripts.run.run_docstr_coverage).

Baselines live under `rules/lint/baselines/` (Vale + pydoclint). Docstring lint config lives in
`pyproject.toml` under `tool.pydoclint`.

---

## Sub-Readmes

- `prose/README.md`
- `markdown/README.md`

---

## Notes

- Pre-commit config lives at repo root: `.pre-commit-config.yaml`.
- mdformat config lives at `.config/lint/markdown/.mdformat.toml`.
