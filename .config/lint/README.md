# Lint Configs

This folder centralizes linting and formatting configs used by repo tooling and pre-commit hooks.

---

## Layout

- `codespell.ini`: codespell config (pre-commit codespell hook).
- `markdown/.markdownlint-cli2.yaml`: markdownlint config (scripts.checks.check_markdown_lint).
- `markdown/mermaid.json`: Mermaid CLI config (scripts.checks.check_mermaid_render).

---

## Notes

- Pre-commit config lives at repo root: `.pre-commit-config.yaml`.
- mdformat config lives at repo root: `.mdformat.toml`.
