# 09 Ops Foundation: Evidence Pack

- **Last Updated**: 2026-02-20

______________________________________________________________________

## DDB-09.01 POC Evidence Pack Template

### DDB-09.01.01 Evidence checklist

| Artifact                  | Purpose                                     | Reference                                                                               |
| ------------------------- | ------------------------------------------- | --------------------------------------------------------------------------------------- |
| `sla_metrics.csv`         | L1/L2/L3 latency and throughput metrics     | GOV-06.07 in `docs/research/platform/governance/sections/06_sla_baselines.md`           |
| `health_snapshot.json`    | data map health snapshot                    | GOV-03.01 in `docs/research/platform/governance/sections/03_health_score.md`            |
| `quality_report.json`     | quality gate results and drift metrics      | GOV-02.03 in `docs/research/platform/governance/sections/02_quality_gates.md`           |
| `backfill_report.json`    | backfill windows and reconciliation results | GOV-07.02 in `docs/research/platform/governance/sections/07_reconciliation_pipeline.md` |
| `lineage_snapshot.json`   | lineage output snapshot                     | GOV-02.06 in `docs/research/platform/governance/sections/02_lineage_events.md`          |
| `audit_report.json`       | access and change audit coverage            | GOV-05.08 in `docs/research/platform/governance/sections/05_audit_report.md`            |
| `ops_drill.md`            | HA failover and incident drill records      | GOV-03.03 in `docs/research/platform/governance/sections/03_drill_checklist.md`         |
| `plugin_inventory.json`   | plugin list, versions, and node coverage    | DDB-03.09 in `docs/research/vendors/dolphindb/sections/03_ecosystem_integrations.md`    |
| `connector_versions.json` | SDK and connector versions                  | DDB-01.09 in `docs/research/vendors/dolphindb/sections/01_version_facts.md`             |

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
