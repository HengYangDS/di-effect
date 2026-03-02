# Degradation Ladder

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](../07_HOT_PATH_SLA_RUNBOOK.md)

> **Goal**: Preserve the 5s SLA by reducing hot path work.

Ordered actions:

1. Drop heavy metrics from L1 (keep OHLCV only).
1. Increase watermark for late-event handling.
1. Batch patch writes (reduce patch frequency).
1. Defer L2 enrich and non-critical joins.
1. Trigger L3 backfill and reconcile.

Rules:

- Record each degradation action in the audit sink.
- Roll back degradations only after 3 clean windows.
