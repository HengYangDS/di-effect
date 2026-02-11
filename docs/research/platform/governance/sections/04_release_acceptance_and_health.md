# 04 Performance and Cost: Release Acceptance and Health

## 4.7 Data Product Release Acceptance Checklist

Gates:

- L1 tick/snapshot/minute P99 meets the baseline in 6.7 with required trading-hour coverage.
- Quality gate passes (see 2.3).
- PIT gaps = 0.
- Data map/lineage/audit complete; access roles validated.
- Rollback and degradation drills completed.

Deliverables:

- `sla_metrics.csv`, `quality_report.json`, `lineage_snapshot.json`.
- `release_notes.md`, `runbook.md`, `diff_report.md`.

Notes:

- Failed acceptance blocks release and sends data to quarantine.
- Service-layer rate limits and quotas must be configured before go-live.
- Use this deliverables list as the evidence pack template for related sections.

## 4.8 Data Map Health Score and Alert Routing

| Status | Score | Example trigger | Response |
| --- | --- | --- | --- |
| green | >= 90 | all SLA met | routine check |
| yellow | 75-89 | P99 near threshold | confirm in 30 min |
| red | < 75 | SLA breach/quality fail | stabilize in 5 min |

Alert event (JSON):

```json
{
  "event_type": "health_alert",
  "dataset_id": "ds://market/minute_rt",
  "score": 72,
  "status": "red",
  "signals": {"e2e_latency_ms_p99": 6200, "quality_pass": false},
  "runbook_id": "rbk_l1_hotpath_001",
  "owner": "data-platform",
  "ts": "2026-02-10T12:00:00Z"
}
```

Notes:

- Alert rules must align with runbook thresholds.
- `status` drives routing only; runbooks define actions.
- Thresholds align with SLA baselines in 6.7.
