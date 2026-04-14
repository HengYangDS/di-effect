---
Status: stable
Date: 2026-04-14
---

# Observability and Contracts: SLA Metrics

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-03-27

## GOV-09.01 SLA/SLI Metrics and Dashboards

Metric list:

| Metric             | Collection point | Window                        | Meaning       |
| ------------------ | ---------------- | ----------------------------- | ------------- |
| e2e_latency_ms_p99 | publish          | `policy.metric.window.fast`   | L1 end-to-end |
| freshness_s        | data map         | `policy.metric.window.fast`   | freshness     |
| quality_pass       | gate             | `policy.metric.window.hourly` | quality gate  |
| patch_backlog_rows | patch            | `policy.metric.window.fast`   | patch backlog |
| pit_gap_count      | audit            | `policy.metric.window.daily`  | PIT gaps      |

Dashboard partitions:

- L1 hot path: latency/freshness/patch.
- L2/L3: quality/cost/usage.
- Tenant view: QPS/cost/over-limit counts.

Notes:

- Metrics use unified naming across systems.
- Dashboards are read-only; edits require approval.
- Alert thresholds align with the baselines per GOV-06.07 in
  [sla-sla-baselines.md](./sla-sla-baselines.md) and runbook rules.
- `sla_metrics.csv` per GOV-04.07 in
  [release-release-acceptance.md](./release-release-acceptance.md) should follow this metric list.
- Vendor evidence packs should map to these names for consistent reporting.
- Resolve metric window placeholders via governance policy; keep windows consistent across
  dashboards and data map sync.