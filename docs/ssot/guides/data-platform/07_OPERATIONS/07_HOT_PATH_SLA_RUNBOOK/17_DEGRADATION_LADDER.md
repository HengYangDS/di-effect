# Degradation Ladder

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../07_HOT_PATH_SLA_RUNBOOK.md](../07_HOT_PATH_SLA_RUNBOOK.md)

> **Goal**: Preserve the 5s SLA by reducing hot path work.

Ordered actions:

1. Drop heavy metrics from L1 (keep OHLCV only).
2. Increase watermark for late-event handling.
3. Batch patch writes (reduce patch frequency).
4. Defer L2 enrich and non-critical joins.
5. Trigger L3 backfill and reconcile.

Rules:

- Record each degradation action in the audit sink.
- Roll back degradations only after 3 clean windows.

---
