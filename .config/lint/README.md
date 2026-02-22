# Lint Configs

This folder centralizes linting and formatting configs used by repo tooling and pre-commit hooks.

---

## Layout

- `pre-commit-config.yaml`: pre-commit hook definitions (RUN-93, RUN-96).
- `markdown/.markdownlint-cli2.yaml`: markdownlint config (scripts.checks.check_markdown_lint).
- `markdown/mermaid.json`: Mermaid CLI config (scripts.checks.check_mermaid_render).

---

## Notes

- mdformat config lives at repo root: `.mdformat.toml`.
