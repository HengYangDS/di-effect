# 09 Observability and Contracts: SLA Metrics

## 9.1 SLA/SLI Metrics and Dashboards

Metric list:

| Metric | Collection point | Window | Meaning |
| --- | --- | --- | --- |
| e2e_latency_ms_p99 | publish | `policy.metric.window.fast` | L1 end-to-end |
| freshness_s | data map | `policy.metric.window.fast` | freshness |
| quality_pass | gate | `policy.metric.window.hourly` | quality gate |
| patch_backlog_rows | patch | `policy.metric.window.fast` | patch backlog |
| pit_gap_count | audit | `policy.metric.window.daily` | PIT gaps |

Dashboard partitions:

- L1 hot path: latency/freshness/patch.
- L2/L3: quality/cost/usage.
- Tenant view: QPS/cost/over-limit counts.

Notes:

- Metrics use unified naming across systems.
- Dashboards are read-only; edits require approval.
- Alert thresholds align with the baselines in 6.7 and runbook rules.
- `sla_metrics.csv` in 4.7 should follow this metric list.
- Vendor evidence packs should map to these names for consistent reporting.
- Resolve metric window placeholders via governance policy; keep windows consistent across dashboards and data map sync.
