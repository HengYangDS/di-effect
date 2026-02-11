# 01 Data Products and Examples: End-to-End Example

## 1.2 End-to-End Example (tick -> minute -> factor -> memmap)

- Ingest: market feeds into `st_tick_raw` with `event_time/ingest_time`, dedup and watermark control.
- Normalize: write to `tick_norm` with standardized IDs and `valid_from/valid_to`.
- Aggregate: time-series engine builds `minute_base`, records `watermark_lag_s`.
- Patch: `minute_patch` for late ticks with `patch_backlog_rows` thresholds.
- Quality: row/null/uniqueness checks; `quality.pass=false` blocks publish.
- Publish: subscriptions/API; update data map health snapshot.
- Export: `minute_base` to parquet/arrow or `numpy.memmap` for research.

Notes:

- `memmap` exports indexed by `schema.name/version` to avoid drift.
- PIT consistency checks required after patch completion.
- Quality gates follow 2.3; reconciliation thresholds follow 7.2.
