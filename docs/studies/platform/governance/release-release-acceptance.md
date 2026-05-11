---
Status: stable
Date: 2026-04-14
---

# Performance and Cost: Release Acceptance

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## GOV-04.07 Data Product Release Acceptance Checklist

Gates:

- L1 tick/snapshot/minute P99 meets the baseline per GOV-06.07 in
  [`sla-sla-baselines.md`](sla-sla-baselines.md) with required trading-hour coverage.
- Quality gate passes (per GOV-02.03 in [`quality-quality-gates.md`](quality-quality-gates.md)).
- PIT gaps = 0.
- Data map/lineage/audit complete; access roles validated.
- Rollback and degradation drills completed.

Deliverables:

- `sla_metrics.csv`, `quality_report.json`, `lineage_snapshot.json`, `audit_report.json`,
  `ops_drill.md`.
- `release_notes.md`, `runbook.md`, `diff_report.md`.

### GOV-04.07.01 Evidence pack alignment

| Deliverable             | Related governance sections                                                                                                                                  | Notes                               |
| ----------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------- |
| `sla_metrics.csv`       | GOV-06.07 in [`sla-sla-baselines.md`](sla-sla-baselines.md), GOV-09.01 in [`observability-sla-metrics.md`](observability-sla-metrics.md)                     | Baselines and metric list.          |
| `quality_report.json`   | GOV-02.03 in [`quality-quality-gates.md`](quality-quality-gates.md), GOV-07.01 in [`quality-quality-drift.md`](quality-quality-drift.md)                     | Rule gates and drift thresholds.    |
| `lineage_snapshot.json` | GOV-02.06 in [`quality-lineage-events.md`](quality-lineage-events.md), GOV-09.03 in [`observability-data-map-sync.md`](observability-data-map-sync.md)       | Lineage events and data map sync.   |
| `audit_report.json`     | GOV-05.08 in [`access-audit-report.md`](access-audit-report.md), GOV-09.06 in [`observability-security-baseline.md`](observability-security-baseline.md)     | Audit report and security baseline. |
| `ops_drill.md`          | GOV-03.03 in [`operations-drill-checklist.md`](operations-drill-checklist.md), GOV-09.04 in [`observability-chaos-drills.md`](observability-chaos-drills.md) | Drill checklist and chaos drills.   |
| `runbook.md`            | GOV-03.02 in [`operations-runbook-template.md`](operations-runbook-template.md)                                                                              | Runbook template.                   |
| `diff_report.md`        | GOV-06.05 in [`sla-change-impact.md`](sla-change-impact.md)                                                                                                  | Change impact summary.              |

Notes:

- Failed acceptance blocks release and sends data to quarantine.
- Service-layer rate limits and quotas must be configured before go-live.
- Use this deliverables list as the evidence pack template for related sections.
- Vendor evidence packs should map to these deliverables; templates live in
  [docs/studies/vendors/](../../vendors/).
