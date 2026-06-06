# Design: OpenSpec SDD Control Plane Audit Summary Surface Consistency

---

## Summary SSOT

Status counts are row-derived and belong in the control-plane audit summary helper module. The
report builder uses that shared helper for both top-level summary counts and boundary-class summary
counts. Integrity reuses the same helper to recompute expected values rather than carrying a second
counting algorithm.

## Integrity Check

The new integrity check is named `summary_surfaces_match_rows`.

It compares:

- top-level summary count fields against the full row set
- boundary-class summary count fields against rows belonging to each declared boundary class

Mismatch evidence is emitted as field paths such as `summary.row_count` or
`boundary_classes.mutable_truth.covered_count`.

## Review Semantics

Summary drift changes integrity status to `review` and increments issue count. The audit command
still exits successfully because it is a read-only report surface rather than an enforcement gate.
