---
apply: always
---

# MCP Tooling

Use this rule for `.config/tooling/mcp/**`, `tools/mcp/**`, `.ai/mcp/**`, and
`packages/di-effect-tooling/src/di_effect_tooling/mcp/**`.

---

## Canonical sources

- Read `AGENTS.md` first.
- Use `tools/mcp/README.md` for MCP truth surfaces and operational boundaries.
- Treat `.config/tooling/mcp/assembly.toml`, `catalog.toml`, `targets.toml`, and `runtime.toml` as
  tracked source-of-truth inputs.

---

## Working expectations

- Do not edit generated example JSON as if it were source.
- Keep repo-local `.ai/mcp/mcp.json` treated as local rendered output, not shared truth.
- Distinguish official tool semantics from repo-local bridges and wrappers.
- When changing MCP config composition, prefer SSOT inputs and render/install flows over manual JSON
  edits.
