# Design: OpenSpec SDD Control Plane Audit Owner And Artifact Summaries

---

## Owner Summary

`owner_summary` is derived from `owner_capability` on audit rows.

It publishes:

- `owner_capability_count`
- `owners`, keyed by owner capability, with row and status counts

## Artifact Summary

`artifact_summary` is derived from `related_paths` on audit rows.

It publishes:

- `row_count`: rows that reference related artifact paths
- `artifact_count`: total related artifact path references
- `artifact_paths`: path reference counts keyed by artifact path

## Integrity Checks

The integrity object recomputes both summaries from rows and reports mismatched summary fields as
read-only review evidence. The audit command remains non-blocking.
