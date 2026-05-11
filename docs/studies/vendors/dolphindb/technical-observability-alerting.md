---
Status: stable
Date: 2026-04-14
---

# Implementation Core: Observability and Alerting

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## DDB-05.03 Observability and Alerting (Minimum Viable)

### DDB-05.03.01 System metrics

- CPU, RAM, disk IO, network.
- DFS chunk replication and node availability.

### DDB-05.03.02 Streaming metrics

- End-to-end lag.
- Backlog size.
- Subscription success rate and disconnects.

### DDB-05.03.03 Query metrics

- P50/P95/P99 latency.
- Concurrency and queue depth.
- Slow query and full-scan ratios.

### DDB-05.03.04 Alert guidance

- Stream lag over threshold.
- Replica count below target.
- Critical task failures or excessive retries.

### DDB-05.03.05 Metric naming alignment

| Metric                        | Meaning              | Notes                        |
| ----------------------------- | -------------------- | ---------------------------- |
| `hot.e2e_latency_ms`          | Hot path P99 latency | L1 key metric                |
| `hot.minute_publish_delay_ms` | Minute publish delay | L1 key metric                |
| `patch.backlog_rows`          | Patch backlog size   | Tied to runbook thresholds   |
| `data.freshness.s`            | Data freshness       | Align with SLA               |
| `quality.pass`                | Quality gate status  | Fail blocks publish          |
| `pit.gap.count`               | PIT gap count        | Align with runbook threshold |

Notes:

- Metrics are signals and should not be written as metadata keys.
- Keep thresholds consistent with runbook definitions
  ([`docs/guides/data-platform/operations/hot-path-sla-5s.md`][ref-1]).

### DDB-05.03.06 L1 health score mapping

| Signal            | DolphinDB source            | Data map field                | Target (ref)                                                                                               | Notes                 |
| ----------------- | --------------------------- | ----------------------------- | ---------------------------------------------------------------------------------------------------------- | --------------------- |
| E2E P99           | stream tables/subscriptions | `hot_e2e_latency_p99_ms`      | DDB-07.05 in [`poc-planning-acceptance-metrics.md`](poc-planning-acceptance-metrics.md) (L1 P99)           | event_time to publish |
| Publish delay P99 | minute_base/minute_rt       | `minute_publish_delay_p99_ms` | DDB-07.05 in [`poc-planning-acceptance-metrics.md`](poc-planning-acceptance-metrics.md) (publish delay)    | minute_end to publish |
| Patch backlog     | minute_patch                | `patch_backlog_rows`          | DDB-07.05 in [`poc-planning-acceptance-metrics.md`](poc-planning-acceptance-metrics.md) (patch backlog)    | aligned with runbook  |
| Watermark lag     | stream engine watermark     | `watermark_lag_ms`            | DDB-07.05 in [`poc-planning-acceptance-metrics.md`](poc-planning-acceptance-metrics.md) (watermark lag)    | short buffering only  |
| quality.pass      | custom checks               | `quality_pass`                | DDB-07.05 in [`poc-planning-acceptance-metrics.md`](poc-planning-acceptance-metrics.md) (quality.pass)     | fail forces red       |
| lineage coverage  | external lineage            | `lineage_coverage_pct`        | DDB-07.05 in [`poc-planning-acceptance-metrics.md`](poc-planning-acceptance-metrics.md) (lineage coverage) | gold default          |

Notes:

- `health_score` and `health_status` are derived by runbook rules.
- Health fields write to data map snapshots, not policy metadata keys.

[ref-1]: ../../../guides/data-platform/operations/hot-path-sla-5s.md
