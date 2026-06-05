# Design: OpenSpec SDD Control Plane Audit Summary Consistency

---

## Integrity Check

The residual summary remains a derived projection from row-level residual evidence. The integrity
builder accepts the assembled `residual_summary`, recomputes the expected summary from the same row
set, and reports mismatched fields.

The check is named `residual_summary_matches_rows`.

## Review Semantics

Mismatch evidence changes integrity status to `review` and increments issue count. The audit command
still exits successfully because the audit is a report surface, not a mutation or enforcement gate.

## Boundary

The summary builder remains the single code path for residual summary derivation. Integrity reuses
that builder for comparison instead of creating a second counting algorithm.
