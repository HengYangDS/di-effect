# Appendix P: Ops Report Template (Minimal)

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../90_APPENDIX.md](../90_APPENDIX.md)

> **Goal**: Provide a lightweight weekly ops summary without deep detail.

Required sections:

| Section               | Content (minimal)                             |
| --------------------- | --------------------------------------------- |
| Window                | start/end dates                               |
| Run summary           | run counts, success rate, top failures        |
| Quality and freshness | `quality.pass` rate, `data.freshness.s` trend |
| PIT/CDC               | incidents, replay windows, recovery status    |
| Data map              | coverage %, gap count, index lag              |
| Releases              | promoted/rolled back versions                 |
| Cost highlights       | top 3 cost drivers by `ownership.team`        |
| Actions               | open items and owners                         |

Notes:

- Use signals and audit logs as the data source.
- Keep report access scoped by role.

### Data Map Health Panel (Minimal)

> **Goal**: Summarize health status in the weekly ops report.

Minimum fields:

- `health_status`, `health_score`, `hot_e2e_latency_p99_ms`, `patch_backlog_rows`

Example panel snippet (Grafana-style, illustrative):

```json
{
  "title": "Data Map Health Status",
  "type": "table",
  "targets": [
    {
      "expr": "latest_by(dataset_id, health_status, health_score, hot_e2e_latency_p99_ms, patch_backlog_rows)"
    }
  ]
}
```

Notes:

- Align thresholds with the hot path runbook.
- Use the data map snapshot as the source of truth.

### Governance KPIs (Minimal)

> **Goal**: Track platform health with a small, stable KPI set.

| KPI                   | Meaning                   | Target           |
| --------------------- | ------------------------- | ---------------- |
| `gold_sla_pass_rate`  | gold datasets meeting SLA | >= 99%           |
| `quality_gate_pass`   | quality gate pass rate    | >= 98%           |
| `replay_success_rate` | replay/patch success rate | >= 95%           |
| `cost_per_dataset`    | monthly unit cost         | decreasing trend |
| `incident_mttr`       | mean time to recover      | \<= 30 min       |

Notes:

- KPIs should be derived from audit + data map snapshots.
- Leadership views stay aggregated; ops views retain drill-down.

---
