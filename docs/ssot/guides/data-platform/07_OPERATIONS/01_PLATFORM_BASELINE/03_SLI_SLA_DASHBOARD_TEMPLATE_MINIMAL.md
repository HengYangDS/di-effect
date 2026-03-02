# SLI/SLA Dashboard Template (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Platform
  Baseline](../01_PLATFORM_BASELINE.md)

> **Goal**: Provide a shared dashboard layout for platform SLI/SLA review.

Panels (minimum):

| Panel         | Signals                                         | Notes             |
| ------------- | ----------------------------------------------- | ----------------- |
| Freshness SLA | `data.freshness.s` vs `obs.freshness_sla_s`     | tier overlay      |
| Quality gate  | `quality.pass`                                  | block on false    |
| Latency       | `hot.e2e_latency_ms` p95/p99                    | hot path only     |
| Lineage       | `lineage.coverage_pct`, `lineage.refresh.lag_s` | gold gated        |
| Data map      | `data.map.index.lag_s`, `data.map.ui.p95_ms`    | ops visibility    |
| Audit health  | `audit.degraded`                                | must be 0 in prod |

Notes:

- Use [Data Platform - Operations Runbook - Hot Path SLA (5s)](../07_HOT_PATH_SLA_RUNBOOK.md) for L1
  latency thresholds.
- Keep panels tagged by `catalog.tier` and `ownership.team`.
