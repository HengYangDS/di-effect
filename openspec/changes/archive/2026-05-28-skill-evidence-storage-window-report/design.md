# Design

## Decision

Extend the existing evidence storage audit renderer instead of changing the storage model. The JSON
payload already includes `tail_sample_rows`, and the scanner already uses row-and-byte-bounded JSONL
helpers for Chronicle and other approved append-only streams. The missing part is the Markdown
projection consumed by agents and maintainers.

The report should display both:

- `Tail sample row limit`
- `Tail sample byte limit`

This keeps the storage decision visible without introducing volatile exact row counts for known
bounded streams.

## Reuse

- Reuse `build_skill_evidence_storage_audit(...)` and its existing `tail_sample_rows` field.
- Reuse the current Markdown renderer and artifact check path.
- Reuse focused storage audit unit tests.

## Tradeoffs

The report still does not print exact sampled row counts for known bounded streams. That is
intentional: exact counters would drift on routine appends and would weaken the stable artifact
contract. The global row limit is stable enough to prove the query boundary while leaving exact
metrics scoped to projection candidates.
