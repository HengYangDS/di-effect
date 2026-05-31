---
apply: always
---

# AI Assistant Project Rules

These files are thin adapters for JetBrains AI Assistant project rules.

- Canonical repo instructions still live in [Agent Entry Points](../../AGENTS.md),
  [Docs Index](../../docs/README.md), [Rules System](../../rules/README.md),
  [OpenSpec change workflow](../../openspec/changes/README.md), and
  [MCP runtime and bridge guidance](../../tools/mcp/README.md).
- Use [`repo-baseline.md`](repo-baseline.md) as the repo-wide **Always** rule.
- Use [`self-review.md`](self-review.md) as the **Path to rules for AI Self-Review** target.
- Attach the scoped rule files below via **By file patterns** in PyCharm AI Assistant settings:

  - [`python-implementation.md`](python-implementation.md): `packages/**`, `tests/**`,
    [`conftest.py`](../../conftest.py), [`sitecustomize.py`](../../sitecustomize.py)
  - [`docs-governance.md`](docs-governance.md): `docs/**`, `rules/**`
  - [`openspec-workflow.md`](openspec-workflow.md): `openspec/**`
  - [`mcp-tooling.md`](mcp-tooling.md): `.config/tooling/mcp/**`, `tools/mcp/**`, `.ai/mcp/**`,
    `packages/di-effect-tooling/src/di_effect_tooling/mcp/**`

## Projection Taxonomy

<!-- DOC-AUTO: aiassistant_rules_taxonomy -->

| Role     | Owns                                                                    | Physical Surface                  | Must Not Own                                                      |
| -------- | ----------------------------------------------------------------------- | --------------------------------- | ----------------------------------------------------------------- |
| Index    | host setup projection and file-pattern routing summary                  | [AI Assistant Rules](README.md)   | canonical repo instructions or duplicated rule truth              |
| Baseline | repo-wide always-on host adapter                                        | [Repo Baseline](repo-baseline.md) | branch policy, worktree lifecycle, or package boundary authority  |
| Review   | AI Assistant self-review output shape and finding priority              | [Self Review](self-review.md)     | primary review policy or quality gate implementation              |
| Scoped   | path-pattern host adapters for Python, docs, OpenSpec, and MCP surfaces | [scoped AI Assistant rules](./)   | source-of-truth policy, version floors, or generated MCP payloads |

<!-- /DOC-AUTO -->
