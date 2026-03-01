# Data Model (PIT + Factor)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Daily E2E](../11_QUANT_DAILY_E2E.md)

> **Section Goal**: Keep PIT zipper and factor schema aligned with the pipeline outputs.

| Table                               | Responsibility         | Notes                                                                                                            |
| ----------------------------------- | ---------------------- | ---------------------------------------------------------------------------------------------------------------- |
| `dfs://ods/a_share_daily_zipper`    | PIT zipper history     | `pk`, `payload`, `valid_from_ts`, `valid_to_ts`, `is_current` (as-of via `valid_from_ts <= as_of < valid_to_ts`) |
| `dfs://factor/a_share_factor_daily` | Cross-sectional factor | `trade_date`, `symbol`, `ret`, `zscore`                                                                          |

Checkpoint + watermark artifacts are persisted alongside the run:

| Artifact                | Responsibility          | Notes                         |
| ----------------------- | ----------------------- | ----------------------------- |
| `cdc_checkpoint.json`   | Resume point for CDC    | last source + ingest position |
| `cdc_watermark.json`    | Job watermark           | event time + updated_at       |
| `factor_stats.json`     | Factor stats            | mean/sigma/count              |
| `quality_snapshot.json` | Snapshot quality report | row_count + schema checks     |
| `quality_factor.json`   | Factor quality report   | row_count + schema checks     |
