# Design

---

## Decision

Add an optional `max_bytes` argument to the canonical JSONL tail helpers:

```python
tail_jsonl_lines(path, max_lines=..., max_bytes=...)
tail_jsonl_mappings(path, max_rows=..., max_bytes=...)
```

The helper still returns only complete JSONL lines. If the byte boundary lands inside a row, the
partial prefix row is discarded. This preserves JSONL parsing correctness while bounding the amount
of tail data that agent-facing consumers can read.

## Boundary

This change separates write-side durability from read-side query cost:

- JSONL remains the append-only fact stream for Chronicle and local evidence.
- Recent-row consumers use row+byte-bounded tails when they do not need full history.
- Full-stream streaming remains valid for aggregate or matching queries that intentionally scan.
- Indexed projections remain a separate governed step, justified only by repeated random-access,
  join, or long-window analytics evidence.

## Why Not Replace JSONL

The current problem is not that append-only JSONL is categorically wrong. The problem is that
row-count-only tail reads can still be too large when rows are large. Replacing the storage engine
would introduce a second truth surface before exhausting the simpler mechanism: bound the existing
reader by bytes and keep projection pressure visible through the existing storage audit.

## Parser Choice

Parser speed is separate from storage shape. This change does not add a new parser dependency.
Optional faster parsing may enter through the existing canonical stdlib JSON helpers only after
profiling proves JSON parsing, not IO shape or prompt exposure, is the bottleneck.
