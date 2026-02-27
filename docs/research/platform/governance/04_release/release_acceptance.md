# 04 Performance and Cost: Release Acceptance

- **Last Updated**: 2026-02-20

## GOV-04.07 Data Product Release Acceptance Checklist

Gates:

- L1 tick/snapshot/minute P99 meets the baseline per GOV-06.07 in `../06_sla/sla_baselines.md` with
  required trading-hour coverage.
- Quality gate passes (per GOV-02.03 in `../02_quality/quality_gates.md`).
- PIT gaps = 0.
- Data map/lineage/audit complete; access roles validated.
- Rollback and degradation drills completed.

Deliverables:

- `sla_metrics.csv`, `quality_report.json`, `lineage_snapshot.json`, `audit_report.json`,
  `ops_drill.md`.
- `release_notes.md`, `runbook.md`, `diff_report.md`.

### GOV-04.07.01 Evidence pack alignment

| Deliverable             | Related governance sections                                                                            | Notes                               |
| ----------------------- | ------------------------------------------------------------------------------------------------------ | ----------------------------------- |
| `sla_metrics.csv`       | GOV-06.07 in `../06_sla/sla_baselines.md`, GOV-09.01 in `../09_observability/sla_metrics.md`           | Baselines and metric list.          |
| `quality_report.json`   | GOV-02.03 in `../02_quality/quality_gates.md`, GOV-07.01 in `../02_quality/quality_drift.md`           | Rule gates and drift thresholds.    |
| `lineage_snapshot.json` | GOV-02.06 in `../02_quality/lineage_events.md`, GOV-09.03 in `../09_observability/data_map_sync.md`    | Lineage events and data map sync.   |
| `audit_report.json`     | GOV-05.08 in `../05_access/audit_report.md`, GOV-09.06 in `../09_observability/security_baseline.md`   | Audit report and security baseline. |
| `ops_drill.md`          | GOV-03.03 in `../03_operations/drill_checklist.md`, GOV-09.04 in `../09_observability/chaos_drills.md` | Drill checklist and chaos drills.   |
| `runbook.md`            | GOV-03.02 in `../03_operations/runbook_template.md`                                                    | Runbook template.                   |
| `diff_report.md`        | GOV-06.05 in `../06_sla/change_impact.md`                                                              | Change impact summary.              |

Notes:

- Failed acceptance blocks release and sends data to quarantine.
- Service-layer rate limits and quotas must be configured before go-live.
- Use this deliverables list as the evidence pack template for related sections.
- Vendor evidence packs should map to these deliverables; templates live in `docs/research/vendors`.
