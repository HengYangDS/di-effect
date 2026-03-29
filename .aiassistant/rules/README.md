---
apply: always
---

# AI Assistant Project Rules

These files are thin adapters for JetBrains AI Assistant project rules.

- Canonical repo instructions still live in [`AGENTS.md`](../../AGENTS.md),
  [`docs/README.md`](../../docs/README.md), [`rules/README.md`](../../rules/README.md),
  [`openspec/changes/README.md`](../../openspec/changes/README.md), and
  [`tools/mcp/README.md`](../../tools/mcp/README.md).

- Use [`repo-baseline.md`](repo-baseline.md) as the repo-wide **Always** rule.
- Use [`self-review.md`](self-review.md) as the **Path to rules for AI Self-Review** target.
- Attach the scoped rule files below via **By file patterns** in PyCharm AI Assistant settings:

  - [`python-implementation.md`](python-implementation.md): `packages/**`, `scripts/**`, `tests/**`, [`conftest.py`](../../conftest.py),
    [`sitecustomize.py`](../../sitecustomize.py)

  - [`docs-governance.md`](docs-governance.md): `docs/**`, `rules/**`
  - [`openspec-workflow.md`](openspec-workflow.md): `openspec/**`
  - [`mcp-tooling.md`](mcp-tooling.md): `.config/tooling/mcp/**`, `tools/mcp/**`, `.ai/mcp/**`,
    `packages/di-effect-tooling/src/di_effect_tooling/mcp/**`
