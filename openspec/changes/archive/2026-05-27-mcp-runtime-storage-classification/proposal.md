# Proposal: Narrow MCP Runtime Storage Classification

---

## Why

The skill storage audit treats approved large JSONL streams as bounded only when a real reader or
projection owns the stream. During the current audit,
`var/tools/control_plane/mcp_servers/events.jsonl` was classified with the same MCP service-evidence
strategy as `var/tools/mcp/events.jsonl`, but the control-plane path stores server runtime heartbeat
and drift facts rather than MCP tool invocation evidence consumed by the service-evidence reader.

That over-broad whitelist can hide future large-file projection opportunities. The fix is to narrow
the known MCP service-evidence family to the paths that are actually read as service evidence, while
letting large unclassified control-plane server runtime streams route back to the existing skill
portfolio owner for classification.

---

## What Changes

In scope:

- Stop classifying `var/tools/control_plane/mcp_servers/events.jsonl` as bounded MCP service
  evidence.
- Keep `var/tools/mcp/events.jsonl` and nested `var/tools/mcp/**/mcp_servers/events.jsonl`
  classified as bounded MCP service/smoke evidence.
- Add a focused regression test for the false-negative storage classification.
- Update the agent-surface contract and skill-evolution reference.

Out of scope:

- Replacing JSONL as the write-side primitive for runtime facts.
- Adding SQLite, DuckDB, `orjson`, or a new storage registry.
- Changing MCP server runtime write paths.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=agent-evidence-streams; reuse=extend; change=control-plane MCP
  server runtime JSONL streams must not be whitelisted as MCP service-evidence streams unless a
  bounded reader/projection is declared; facet:surface=skills; facet:lifecycle=validation

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/evidence/storage.py`
  - `tests/unit/di_effect_tooling/repo/opportunity/test_skill_evidence_storage.py`
  - `skills/di-effect-skill-portfolio-governance/references/skill_evolution_reference.md`
  - `openspec/specs/agent-surface-contracts/spec.md`

- Operational risks:

  - If the control-plane MCP server runtime log grows past the large-stream threshold before a
    bounded consumer is declared, `skill-scan` will correctly emit an existing-skill storage
    projection opportunity.
  - Existing MCP tool invocation and smoke evidence streams remain bounded and should not emit
    opportunities solely due to routine append growth.
