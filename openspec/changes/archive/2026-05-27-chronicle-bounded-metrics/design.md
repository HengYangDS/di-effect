# Design: Bound Chronicle Workflow Metrics Reads

---

## Context

Chronicle is the judged execution record, so JSONL remains the correct write-side primitive for
append-only facts. The problem is read shape, not file format. A routine evidence summary should not
scan the full stream when a recent operational window is enough.

The repository already has canonical helpers for row+byte-bounded JSONL tail reads. Reusing that
surface avoids a new storage engine, a new parser API, or a second evidence registry.

---

## Decision

Use `tail_jsonl_mappings` for agentic workflow weekly metrics and record the selected limits in the
generated artifact.

The metrics keep the existing `throughput.tasks_added` and `throughput.tasks_done` counters. A new
`throughput_window` object records:

- source stream type
- repo-relative path
- maximum rows
- maximum bytes
- sampled rows
- whether the stream exists

This makes the evidence faithful: the numbers are no longer presented as an implicit full-history
query, and the read cost is bounded by construction.

---

## Alternatives

- **SQLite or DuckDB projection**: deferred. A projection is justified only after repeated evidence
  shows stable random-access, joins, or long-window analytics that bounded streaming cannot satisfy.
- **`orjson` dependency**: deferred. Parser speed is orthogonal to query shape. Faster parsing does
  not fix full-stream reads, and the current repo rule requires optional JSON backends to enter only
  through canonical stdlib helpers after profiling evidence.
- **Full Chronicle scan with streaming iterator**: rejected for this routine metrics path. It avoids
  materializing the full file but still performs unbounded IO as Chronicle grows.
