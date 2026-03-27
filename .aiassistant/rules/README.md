---
apply: always
---

# AI Assistant Project Rules

These files are thin adapters for JetBrains AI Assistant project rules.

- Canonical repo instructions still live in `AGENTS.md`, `docs/`, `rules/`, `openspec/`, and
  `tools/mcp/README.md`.
- Use `repo-baseline.md` as the repo-wide **Always** rule.
- Use `self-review.md` as the **Path to rules for AI Self-Review** target.
- Attach the scoped rule files below via **By file patterns** in PyCharm AI Assistant settings:
  - `python-implementation.md`: `packages/**`, `scripts/**`, `tests/**`, `conftest.py`,
    `sitecustomize.py`
  - `docs-governance.md`: `docs/**`, `rules/**`
  - `openspec-workflow.md`: `openspec/**`
  - `mcp-tooling.md`: `.config/tooling/mcp/**`, `tools/mcp/**`, `.ai/mcp/**`,
    `packages/di-effect-tooling/src/di_effect_tooling/mcp/**`
