# 09 Ops Foundation: Evidence Pack

## DDB-09.01 POC Evidence Pack Template

### DDB-09.01.01 Evidence checklist

- `sla_metrics.csv`: L1/L2/L3 latency and throughput metrics.
- `health_snapshot.json`: data map health snapshot (health fields included).
- `quality_report.json`: quality gate results and drift metrics.
- `backfill_report.json`: backfill windows and reconciliation results.
- `lineage_snapshot.json`: lineage output snapshot.
- `audit_report.json`: access and change audit coverage.
- `ops_drill.md`: HA failover and incident drill records.

### DDB-09.01.02 Evidence pack summary (JSON)

```json
{
  "run_id": "poc_YYYY_MM_DD",
  "window": "YYYY-MM-DD/YYYY-MM-DD",
  "datasets": ["ds://market/minute_rt", "ds://market/minute_pit"],
  "sla": {
    "p99_e2e_s": "p99_e2e_s_value",
    "p99_publish_delay_s": "p99_publish_delay_s_value",
    "patch_backlog_rows": "patch_backlog_rows_value"
  },
  "quality": {
    "gate_pass": true,
    "rule_fail_count": "rule_fail_count_value",
    "lineage_coverage": "lineage_coverage_value"
  },
  "consistency": {
    "pit_diff_pct": "pit_diff_pct_value",
    "replay_idempotent": true
  },
  "audit": {
    "event_coverage": "event_coverage_value",
    "exceptions": "exception_count"
  },
  "reliability": {
    "availability_pct": "availability_pct_value",
    "rto_s": "rto_s_value"
  },
  "notes": ["pass", "ready for pilot"]
}
```
