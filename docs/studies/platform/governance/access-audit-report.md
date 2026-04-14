---
Status: stable
Date: 2026-04-14
---

# Isolation and Ops: Audit Report

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## GOV-05.08 Security and Compliance Audit Report

Audit scope:

- access changes (`access_grant/access_revoke`).
- data exports and external sharing.
- high-risk queries and anomalies.

Report fields:

| Field         | Meaning                 |
| ------------- | ----------------------- |
| report_period | reporting window        |
| dataset_id    | dataset                 |
| access_events | count of access changes |
| export_events | export count            |
| anomalies     | anomaly count           |
| owner         | owner                   |

Notes:

- Monthly reports archived for retention compliance.
- High-risk datasets may require weekly reporting.
- `audit_report.json` aligns with the GOV-04.07 in
  [`release-release-acceptance.md`](release-release-acceptance.md) deliverables list.