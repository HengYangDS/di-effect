# Proposal: JSONL Evidence Query Boundary

---

## Summary

Bound append-only JSONL evidence consumption so Chronicle, MCP service evidence, workflow metrics,
and skill evidence mining do not require full-file materialization for common query paths.

## Problem

Runtime evidence streams such as `var/system/chronicle.jsonl`, `var/tools/mcp/events.jsonl`, and
policy timing JSONL can grow into multi-megabyte files. JSONL remains a good append-only journal,
but linear full-file reads make query paths pay unnecessary IO, memory, and agent-context costs.
Large JSONL files also break skill discovery when bounded evidence readers drop oversized files
entirely.

## Reuse Decision

`extend`: keep the existing JSONL carrier, Chronicle compaction command, and optional dependency
registry. Add shared bounded read primitives and route consumers through them instead of introducing
a new datastore or parallel evidence registry.

## Scope

- Add streaming and tail-read JSONL helpers in the existing stdlib JSONL loader surface.
- Make JSON parsing prefer the existing optional `orjson` serialization backend when installed.
- Refactor Chronicle runtime-row loading, MCP service evidence, policy timing trend reads, workflow
  metrics, and skill evidence mining to use bounded JSONL reads.
- Add focused tests for large append-only evidence files.

## Out Of Scope

- Replacing Chronicle with SQLite, DuckDB, or a new indexed database.
- Changing the Chronicle append-only fact contract.
- Creating new skills or a new evidence registry.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=agent-evidence-query-boundary; reuse=extend; change=keep
  append-only JSONL facts query-bounded for Chronicle, workflow metrics, skill evidence, and
  agent-facing evidence consumers; facet:surface=skills

## Validation

- Focused JSONL, Chronicle, MCP service evidence, policy timing, workflow summary, and skill
  evidence tests.
- `skill-scan --check` and `skill-proof --check --fail-on-findings`.
- OpenSpec strict validation and changed-scope policy.
