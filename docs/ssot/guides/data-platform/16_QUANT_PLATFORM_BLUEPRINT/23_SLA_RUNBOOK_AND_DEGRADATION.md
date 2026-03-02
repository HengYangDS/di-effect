# SLA Runbook and Degradation

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Blueprint (Centralized,
  Non-Colo)](../16_QUANT_PLATFORM_BLUEPRINT.md)

> **Goal**: Keep the 5s SLA stable under load.

SLA budget:

- ingest \<= 1s
- normalize + dedupe \<= 1s
- aggregate + write \<= 2s
- publish \<= 1s

Monitor signals:

- `hot.e2e_latency_ms` (p95, p99)
- `hot.watermark_lag_ms`
- `hot.ingest_lag_ms`
- `hot.publish_fail_rate`

Degradation ladder (ordered):

1. Drop heavy metrics from L1 (keep OHLCV only).
1. Increase watermark temporarily (reduce late-event stalls).
1. Reduce patch frequency, batch patch writes.
1. Defer non-critical L2 enrich until L1 stabilizes.
1. Trigger L3 backfill and reconcile.

Operational detail:
[Data Platform - Operations Runbook - Hot Path SLA
(5s)](../07_OPERATIONS/07_HOT_PATH_SLA_RUNBOOK.md).
