# 05 Isolation and Ops: Delivery and Audit

## 5.7 Delivery Package and Self-Service Consumption

Package contents:

- Dataset contract (`dataset_contract.json`).
- Sample queries and usage guide (`README.md`).
- Evidence artifacts per 4.7 (`sla_metrics.csv`, `quality_report.json`, `lineage_snapshot.json`).
- Access request and permission guide (`access_guide.md`).

Checklist:

| Item | Required | Notes |
| --- | --- | --- |
| contract | yes | aligned with `schema.version` |
| samples | yes | 3-5 typical queries |
| sla/quality | yes | last 7 days metrics |
| lineage | yes | complete inputs/outputs |
| runbook | optional | recommended for Gold |

Notes:

- Self-service requires rate limits and quota parameters.
- Package versions track dataset versions.

## 5.8 Security and Compliance Audit Report

Audit scope:

- access changes (`access_grant/access_revoke`).
- data exports and external sharing.
- high-risk queries and anomalies.

Report fields:

| Field | Meaning |
| --- | --- |
| report_period | reporting window |
| dataset_id | dataset |
| access_events | count of access changes |
| export_events | export count |
| anomalies | anomaly count |
| owner | owner |

Notes:

- Monthly reports archived for retention compliance.
- High-risk datasets may require weekly reporting.
