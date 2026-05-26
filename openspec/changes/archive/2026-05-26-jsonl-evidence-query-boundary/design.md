# Design

## First-Principles Boundary

JSONL is acceptable as the write-optimized fact stream because it is append-only, merge-tolerant,
and inspectable as plain text. It is not acceptable as the only query model once files grow. Query
surfaces must consume bounded projections, recent tails, or compact summaries rather than treating
the journal as a small document.

## Chosen Shape

- Keep JSONL as the canonical append-only carrier for runtime facts.
- Add shared JSONL streaming helpers so consumers can iterate without reading the whole file into a
  string first.
- Add shared JSONL tail helpers for recent-event queries such as MCP proof freshness and policy
  timing trend windows.
- Stream Chronicle-derived workflow metrics when only aggregate counts are needed.
- Keep Chronicle compaction as the physical repair path for oversized legacy rows.
- Prefer optional `orjson` only through the existing optional dependency registry. If unavailable,
  fall back to the standard library.

## Why Not A New Datastore Now

As of 2026-05-26, Chronicle is local runtime evidence, not high-cardinality analytics. A database
would add operational ownership, migration semantics, corruption handling, and another authority
surface. The smaller correction is to separate write carrier from query consumption. If future
evidence shows multi-key historical queries remain slow after bounded reads and compaction, a
derived index can be added as disposable projection rather than replacing the fact stream.

## Query Rules

- Append-only JSONL producers may continue appending compact rows.
- Freshness, trend, residual, and latest-evidence checks should read bounded tails.
- Runtime-specific Chronicle queries should stream and retain only matching rows.
- Agent-facing reports should cite paths and compact details, not embed full JSONL content.
