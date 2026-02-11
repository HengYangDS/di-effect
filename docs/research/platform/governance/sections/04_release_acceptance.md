# 04 Performance and Cost: Release Acceptance

## 4.7 Data Product Release Acceptance Checklist

Gates:

- L1 tick/snapshot/minute P99 meets the baseline in 6.7 with required trading-hour coverage.
- Quality gate passes (see 2.3).
- PIT gaps = 0.
- Data map/lineage/audit complete; access roles validated.
- Rollback and degradation drills completed.

Deliverables:

- `sla_metrics.csv`, `quality_report.json`, `lineage_snapshot.json`, `audit_report.json`, `ops_drill.md`.
- `release_notes.md`, `runbook.md`, `diff_report.md`.

### 4.7.1 Evidence pack alignment

| Deliverable | Related governance sections | Notes |
| --- | --- | --- |
| `sla_metrics.csv` | 6.7, 9.1 | Baselines and metric list. |
| `quality_report.json` | 2.3, 7.1 | Rule gates and drift thresholds. |
| `lineage_snapshot.json` | 2.6, 9.3 | Lineage events and data map sync. |
| `audit_report.json` | 5.8, 9.6 | Audit report and security baseline. |
| `ops_drill.md` | 3.3, 9.4 | Drill checklist and chaos drills. |
| `runbook.md` | 3.2 | Runbook template. |
| `diff_report.md` | 6.5 | Change impact summary. |

Notes:

- Failed acceptance blocks release and sends data to quarantine.
- Service-layer rate limits and quotas must be configured before go-live.
- Use this deliverables list as the evidence pack template for related sections.
- Vendor evidence packs should map to these deliverables (see vendor research templates).
