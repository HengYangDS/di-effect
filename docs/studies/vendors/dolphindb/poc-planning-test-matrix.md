---
Status: stable
Date: 2026-04-14
---

# Core Templates: POC Test Matrix

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-03-27

## DDB-07.06 POC Test Scenario Matrix

### DDB-07.06.01 Coverage matrix

| Scenario              | Datasets             | Load                                                                                                                                 | Key validation                                                                                                        |
| --------------------- | -------------------- | ------------------------------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------- |
| L1 hot path           | tick/snapshot/minute | peak ingest + realtime agg                                                                                                           | P99 target per DDB-07.05 in [poc-planning-acceptance-metrics.md](./poc-planning-acceptance-metrics.md), watermark lag |
| L2 incremental enrich | news/analyst         | nearline cadence (per GOV-06.07 in [../../platform/governance/sla-sla-baselines.md](../../platform/governance/sla-sla-baselines.md)) | patch consistency                                                                                                     |
| L3 PIT archive        | fundamentals/daily   | nightly backfills                                                                                                                    | PIT diff                                                                                                              |
| Mixed workload        | L1 + research        | concurrent queries                                                                                                                   | L1 latency stability                                                                                                  |

### DDB-07.06.02 Failure and degradation tests

- Upstream delay: use the policy-defined late-event window to validate patch and degrade logic.
- Node restarts: data/compute node restart with recovery timing.
- Resource contention: batch query stress to verify L1 protection.