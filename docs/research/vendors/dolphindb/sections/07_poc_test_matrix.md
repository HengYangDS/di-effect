# 07 Core Templates: POC Test Matrix

## 7.6 POC Test Scenario Matrix

### 7.6.1 Coverage matrix

| Scenario | Datasets | Load | Key validation |
| --- | --- | --- | --- |
| L1 hot path | tick/snapshot/minute | peak ingest + realtime agg | P99 target per 7.5, watermark lag |
| L2 incremental enrich | news/analyst | nearline cadence (see governance 6.7) | patch consistency |
| L3 PIT archive | fundamentals/daily | nightly backfills | PIT diff |
| Mixed workload | L1 + research | concurrent queries | L1 latency stability |

### 7.6.2 Failure and degradation tests

- Upstream delay: use the policy-defined late-event window to validate patch and degrade logic.
- Node restarts: data/compute node restart with recovery timing.
- Resource contention: batch query stress to verify L1 protection.
