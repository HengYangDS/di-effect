# Lint Configs

This folder centralizes linting and formatting configs used by repo tooling and pre-commit hooks.

---

## Layout

- `docstrings/pydoclint-baseline.json`: pydoclint baseline for docstring signature checks.
- `prose/codespell.ini`: codespell config (pre-commit codespell hook).
- `prose/vale/vale.ini`: Vale config (prose lint).
- `prose/vale/vale-baseline.json`: Vale baseline for prose lint.
- `prose/vale/styles/`: Vale style rules.
- `markdown/.markdownlint-cli2.yaml`: markdownlint config (scripts.checks.check_markdown_lint).
- `markdown/mermaid.json`: Mermaid CLI config (scripts.checks.check_mermaid_render).

---

## Sub-Readmes

- `docstrings/README.md`
- `prose/README.md`
- `markdown/README.md`

---

## Notes

- Pre-commit config lives at repo root: `.pre-commit-config.yaml`.
- mdformat config lives at `.config/lint/markdown/.mdformat.toml`.
