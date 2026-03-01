# Validation Checklist

- **Status**: Active

- **Last Updated**: 2026-03-01

- **Reference map**: [Data Platform - Quant Daily E2E](../11_QUANT_DAILY_E2E.md)

- `rows_in` = 6 daily rows after overwrite + insert.

- `cdc_events` = 4 (3 updates + 1 create).

- `zipper_rows` = 9 (baseline + updates in zipper history).

- `factor_rows` = 5 (as-of at 16:00 with no look-ahead).

- `as_of_ts` = `2026-01-02T16:00:00` by default (override via env).

- CSV + checkpoint + watermark outputs exist.

- Quality reports (`quality_snapshot`, `quality_factor`) are `ok=true`.

- If DolphinDB is enabled, `dolphindb.enabled` is true and `dolphindb.error` is empty.
