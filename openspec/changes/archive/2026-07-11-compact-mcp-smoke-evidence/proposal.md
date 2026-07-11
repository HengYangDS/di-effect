# Proposal: Compact MCP Smoke Evidence

---

## Why

MCP smoke events persisted each server's complete tool result. A large delegated response could
inflate one JSONL row enough to evict recent service evidence from the bounded tail reader, while
the reader's 200 KB default made the loss more likely. The event log should preserve proof metadata
and diagnostics without duplicating arbitrarily large tool payloads.

---

## What Changes

In scope:

- Persist only bounded smoke-result fields required for service evidence and diagnosis.
- Increase the default event-log tail budget to 8 MB so recent compact evidence remains readable.
- Add regression proof for compaction and the default tail budget.

Out of scope:

- Do not change live smoke summary output or delegated MCP tool behavior.
- Do not change JSONL transport, service-evidence acceptance semantics, or remote publication.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `mcp-bridge-contracts`: subject=mcp-smoke-evidence-record; reuse=extend; change=bound persisted
  smoke results to proof and diagnostic fields while retaining a practical recent-evidence tail;
  facet:lifecycle=runtime,validation; facet:surface=mcp; facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `di-effect workspace mcp smoke`
  - `di-effect repo check mcp service-evidence`
  - `packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/operations/smoke_command.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/operations/service_evidence.py`
  - `tests/unit/di_effect_tooling/test_mcp_smoke_command.py`
  - `tests/unit/di_effect_tooling/test_mcp_service_events.py`

- Interfaces, migrations, or operational risks:

  - Existing event rows remain readable; only newly appended smoke rows omit large raw `result`
    payloads.
  - Human-facing failure summaries still inspect the in-memory full result before persistence.
