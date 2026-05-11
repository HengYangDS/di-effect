---
Status: stable
Date: 2026-04-14
---

# Data Products and Examples: End-to-End Example

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## GOV-01.02 End-to-End Example (tick to minute to factor to memmap)

- Ingest: market feeds into `st_tick_raw` with `event_time/ingest_time`, dedup and watermark
  control.
- Normalize: write to `tick_norm` with standardized IDs and `valid_from/valid_to`.
- Aggregate: time-series engine builds `minute_base`, records `watermark_lag_s`.
- Patch: `minute_patch` for late ticks with `patch_backlog_rows` thresholds.
- Quality: row/null/uniqueness checks; `quality.pass=false` blocks publish.
- Publish: subscriptions/API; update data map health snapshot.
- Export: `minute_base` to parquet/arrow or `numpy.memmap` for research.

Notes:

- `memmap` exports indexed by `schema.name/version` to avoid drift.
- PIT consistency checks required after patch completion.
- Quality gates follow GOV-02.03 in [`quality-quality-gates.md`](quality-quality-gates.md);
  reconciliation thresholds follow GOV-07.02 in
  [`compliance-reconciliation.md`](compliance-reconciliation.md).
