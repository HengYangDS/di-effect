# Lint Configs

This folder centralizes linting and formatting configs used by repo tooling and pre-commit hooks.

---

## Layout

- `codespell.ini`: codespell config (pre-commit codespell hook).
- `pydoclint-baseline.json`: pydoclint baseline for docstring signature checks.
- `vale-baseline.json`: Vale baseline for prose lint.
- `vale.ini`: Vale config (prose lint).
- `vale/styles/`: Vale style rules.
- `markdown/.markdownlint-cli2.yaml`: markdownlint config (scripts.checks.check_markdown_lint).
- `markdown/mermaid.json`: Mermaid CLI config (scripts.checks.check_mermaid_render).

---

## Notes

- Pre-commit config lives at repo root: `.pre-commit-config.yaml`.
- mdformat config lives at repo root: `.mdformat.toml`.
