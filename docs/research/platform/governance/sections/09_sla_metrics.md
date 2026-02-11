# 09 Observability and Contracts: SLA Metrics

## 9.1 SLA/SLI Metrics and Dashboards

Metric list:

| Metric | Collection point | Window | Meaning |
| --- | --- | --- | --- |
| e2e_latency_ms_p99 | publish | 5m | L1 end-to-end |
| freshness_s | data map | 5m | freshness |
| quality_pass | gate | 1h | quality gate |
| patch_backlog_rows | patch | 5m | patch backlog |
| pit_gap_count | audit | 1d | PIT gaps |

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
