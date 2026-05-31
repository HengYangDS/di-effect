---
apply: always
---

# MCP Tooling

Use this rule for `.config/tooling/mcp/**`, `tools/mcp/**`, `.ai/mcp/**`, and
`packages/di-effect-tooling/src/di_effect_tooling/mcp/**`.

This file is a thin adapter for JetBrains AI Assistant. Canonical repo instructions stay in
[Agent Entry Points](../../AGENTS.md) and the linked MCP surfaces below.

---

## Canonical sources

- Read [Agent Entry Points](../../AGENTS.md) first.
- Use [MCP runtime and bridge guidance](../../tools/mcp/README.md) for MCP truth surfaces and
  operational boundaries.
- Treat [`.config/tooling/mcp/assembly.toml`](../../.config/tooling/mcp/assembly.toml),
  [`.config/tooling/mcp/catalog.toml`](../../.config/tooling/mcp/catalog.toml),
  [`.config/tooling/mcp/targets.toml`](../../.config/tooling/mcp/targets.toml), and
  [`.config/tooling/mcp/runtime.toml`](../../.config/tooling/mcp/runtime.toml) as tracked
  source-of-truth inputs.

---

## Working expectations

- Do not edit generated example JSON as if it were source.
- Keep repo-local `.ai/mcp/mcp.json` treated as local rendered output, not shared truth.
- Distinguish official tool semantics from repo-local bridges and wrappers.
- When changing MCP config composition, prefer SSOT inputs and render/install flows over manual JSON
  edits.
