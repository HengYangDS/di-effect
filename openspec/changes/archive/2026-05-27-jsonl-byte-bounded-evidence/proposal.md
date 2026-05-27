# Proposal: JSONL Byte-Bounded Evidence Reads

---

## Why

The current evidence storage audit correctly treats JSONL as an append-only fact stream, but recent
local evidence shows the remaining risk is not only file size or row count.
`var/system/chronicle.jsonl` can be multi-megabyte with fewer than one thousand rows, and
`var/tools/mcp/events.jsonl` can carry large individual rows. A tail window bounded only by row
count can still pull megabytes into IO, memory, and agent-facing context.

The lower-entropy fix is to strengthen the existing bounded JSONL helper and its consumers. Keep
JSONL as the write-side primitive, keep optional faster parsing behind canonical helpers, and make
agent-facing recent-row reads bounded by both row count and byte budget.

## What Changes

In scope:

- Extend the canonical JSONL tail helpers with an optional byte budget.
- Update skill evidence mining, Chronicle skill evidence, MCP service evidence, policy timing, and
  evidence storage audit readers to use row+byte-bounded tail reads.
- Teach the storage audit to publish the tail sample byte limit and describe known stream strategies
  as row+byte-bounded.
- Add focused tests for byte-bounded JSONL tails and existing consumer behavior.

Out of scope:

- Replacing JSONL with SQLite, DuckDB, or another datastore.
- Adding `orjson` directly to scanner, Chronicle, or MCP consumers.
- Creating another skill or registry for evidence storage.
- Physically compacting existing ignored runtime evidence in this change.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=agent-evidence-query-boundary; reuse=extend; change=recent
  JSONL evidence reads are bounded by row count and byte budget so large rows do not become hidden
  IO or token-cost leaks; facet:surface=skills

## Validation

- Focused JSONL, MCP service evidence, policy timing, and skill evidence tests.
- `di-effect repo opportunity skill-scan --check`.
- `di-effect repo opportunity skill-proof --check --fail-on-findings`.
- OpenSpec strict validation and changed-scope policy.
