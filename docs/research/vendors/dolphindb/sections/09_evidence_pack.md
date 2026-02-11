# 09 Ops Foundation: Evidence Pack

## 9.1 POC Evidence Pack Template

### 9.1.1 Evidence checklist

- `sla_metrics.csv`: L1/L2/L3 latency and throughput metrics.
- `health_snapshot.json`: data map health snapshot (health fields included).
- `quality_report.json`: quality gate results and drift metrics.
- `backfill_report.json`: backfill windows and reconciliation results.
- `lineage_snapshot.json`: lineage output snapshot.
- `audit_report.json`: access and change audit coverage.
- `ops_drill.md`: HA failover and incident drill records.

### 9.1.2 Evidence pack summary (JSON)

```json
{
  "run_id": "poc_2026_02_10",
  "window": "2026-02-01/2026-02-10",
  "datasets": ["ds://market/minute_rt", "ds://market/minute_pit"],
  "sla": {
    "p99_e2e_s": 4.8,
    "p99_publish_delay_s": 4.6,
    "patch_backlog_rows": 80000
  },
  "quality": {
    "gate_pass": true,
    "rule_fail_count": 0,
    "lineage_coverage": 0.96
  },
  "consistency": {
    "pit_diff_pct": 0.3,
    "replay_idempotent": true
  },
  "audit": {
    "event_coverage": 1.0,
    "exceptions": 0
  },
  "reliability": {
    "availability_pct": 99.92,
    "rto_s": 45
  },
  "notes": ["pass", "ready for pilot"]
}
```
