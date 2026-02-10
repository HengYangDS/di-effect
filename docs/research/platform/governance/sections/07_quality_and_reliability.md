# 07 Quality and Reliability

## 7.1 Data Quality Profiles and Drift Monitoring

Goal: monitor distribution drift beyond rule checks.

Profile metrics:

- completeness: null_ratio, missing_rate.
- consistency: key_uniqueness, referential_integrity.
- timeliness: freshness_s, latency_p99.
- distribution: mean/std/quantiles, PSI/KS.

Drift triggers (example):

| Metric | Threshold | Action |
| --- | --- | --- |
| PSI | > 0.2 | alert + observe |
| KS | > 0.1 | replay comparison |
| key quantile shift | > 2x baseline | quarantine |

Notes:

- Track drift by trading session.
- Gold datasets route drift into runbooks.

## 7.2 End-to-End Reconciliation Pipeline

Scope:

- raw vs clean vs feature vs serving.
- realtime vs replay (batch/stream parity).
- PIT vs base (semantic consistency).

Metrics:

- `row_count`, `checksum`, `sum/avg`, `quantile_diff`.

Checklist:

| Check | Grain | Pass threshold |
| --- | --- | --- |
| row_count_diff | date+sym | <= 0.1% |
| checksum_diff | date | 0 |
| quantile_diff | date+sym | <= 0.5% |

Notes:

- Results write to `quality_report.json` and data map snapshots (see 4.7).
- Failures go to quarantine and trigger replay.

## 7.3 Backup/Snapshot/Restore Strategy

Goal: define RPO/RTO and drill frequency by tier.

| Tier | RPO | RTO | Snapshot frequency | Restore drills |
| --- | --- | --- | --- | --- |
| Gold | <= 5 min | <= 60s | every 15 min | monthly |
| Silver | <= 1 h | <= 30 min | daily | quarterly |
| Bronze | <= 24 h | <= 4 h | weekly | semi-annual |

Notes:

- Backups include metadata, access policies, and job configs.
- Restore drills record `restore_run_id` and verification results.

## 7.4 Streaming HA and Subscription Failover

Mechanisms:

- Stream table HA with Raft.
- Subscribers track `last_offset` and `actionName`.
- Failover re-subscribes and replays from offset.

Switch flow:

1. Detect timeout or disconnect.
2. Discover new leader and rebuild subscription.
3. Replay from `last_offset`.
4. Validate `row_count` and `quality_pass`.

Notes:

- Record recovery in `incident_log`.
- Failover must not consume L1 hot pools.

## 7.5 Data Export and Sharing Compliance Gateway

Controls:

- Export levels by `governance.classification`.
- External sharing requires approval and masking.
- Exports log `export_event` and `result_uri`.

Export event (JSON):

```json
{
  "event_type": "data_export",
  "dataset_id": "ds://fundamental/finance_quarterly",
  "owner": "team:data",
  "classification": "confidential",
  "mask_policy": "v2.1",
  "approved_by": "owner:security",
  "result_uri": "oss://export/finance_20260210",
  "ts": "2026-02-10T12:00:00Z"
}
```

Notes:

- Exports must be traceable to approvals and policy versions.
- Attach read-only snapshots and checksums where possible.

## 7.6 Governance KPIs

| KPI | Meaning | Target |
| --- | --- | --- |
| gold_sla_pass_rate | Gold dataset SLA pass rate | >= 99% |
| quality_gate_pass | quality gate pass rate | >= 98% |
| replay_success_rate | replay success rate | >= 95% |
| cost_per_dataset | monthly cost per dataset | decreasing |
| incident_mttr | mean time to recover | <= 30 min |

Notes:

- Tie KPIs to data map health for a single view.
- Exec dashboards show KPIs; ops dashboards keep detail.
