# 09 Observability and Contracts: Metrics and Registry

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

## 9.2 Schema Registry and Contract Validation

Flow:

1. Submit `schema.json` and contract change notes.
2. Auto-check backward/forward compatibility.
3. Generate `schema.version` and register.
4. Pre-release contract diff and sample query checks.

Contract example (JSON):

```json
{
  "dataset_id": "ds://market/minute_rt",
  "schema": {"name": "minute_rt_v1", "version": "1.1.0"},
  "fields": ["ts", "sym", "open", "high", "low", "close", "volume"],
  "compatibility": "backward"
}
```

Notes:

- Incompatible changes must bump `schema.version` major.
- Contract validation failure blocks release.
