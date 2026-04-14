---
Status: stable
Date: 2026-04-14
---

# Ops Foundation: Evidence Pack

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## DDB-09.01 POC Evidence Pack Template

### DDB-09.01.01 Evidence checklist

| Artifact                  | Purpose                                     | Reference                                                                                                                         |
| ------------------------- | ------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| `sla_metrics.csv`         | L1/L2/L3 latency and throughput metrics     | GOV-06.07 in [`../../platform/governance/sla-sla-baselines.md`](../../platform/governance/sla-sla-baselines.md)                   |
| `health_snapshot.json`    | data map health snapshot                    | GOV-03.01 in [`../../platform/governance/operations-health-score.md`](../../platform/governance/operations-health-score.md)       |
| `quality_report.json`     | quality gate results and drift metrics      | GOV-02.03 in [`../../platform/governance/quality-quality-gates.md`](../../platform/governance/quality-quality-gates.md)           |
| `backfill_report.json`    | backfill windows and reconciliation results | GOV-07.02 in [`../../platform/governance/compliance-reconciliation.md`](../../platform/governance/compliance-reconciliation.md)   |
| `lineage_snapshot.json`   | lineage output snapshot                     | GOV-02.06 in [`../../platform/governance/quality-lineage-events.md`](../../platform/governance/quality-lineage-events.md)         |
| `audit_report.json`       | access and change audit coverage            | GOV-05.08 in [`../../platform/governance/access-audit-report.md`](../../platform/governance/access-audit-report.md)               |
| `ops_drill.md`            | HA failover and incident drill records      | GOV-03.03 in [`../../platform/governance/operations-drill-checklist.md`](../../platform/governance/operations-drill-checklist.md) |
| `plugin_inventory.json`   | plugin list, versions, and node coverage    | DDB-03.09 in [`integration-ecosystem.md`](integration-ecosystem.md)                                                               |
| `connector_versions.json` | SDK and connector versions                  | DDB-01.09 in [`fit-assessment-version-facts.md`](fit-assessment-version-facts.md)                                                 |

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
  "plugins": {
    "catalog_endpoint": "plugins.dolphindb.com/plugins",
    "inventory": ["kafka", "parquet", "odbc"]
  },
  "connectors": {
    "python_api_release_notes": "3.0.3",
    "java_api": "3.00.4",
    "jdbc": "baseline",
    "odbc": "baseline"
  },
  "notes": ["pass", "ready for pilot"]
}
```