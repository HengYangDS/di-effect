# 10 Cross-Region and Lifecycle: Lifecycle and Incidents

## 10.4 Retention, Deletion, and Legal Hold

Lifecycle states:

| State | Trigger | Allowed actions | Notes |
| --- | --- | --- | --- |
| active | normal production | read/write | default |
| archived | archive complete | read-only | cold storage |
| legal_hold | legal hold | read-only | deletion blocked |
| purge_pending | deletion approved | read-only | waiting |
| purged | deletion done | no access | audit only |

Deletion flow:

1. Submit deletion request and compliance approval.
2. Validate legal_hold and dependencies.
3. Execute deletion and generate `purge_report.json`.
4. Update data map and audit events.

Notes:

- Legal hold overrides all actions.
- Deletions run in low-traffic windows with rollback plans.

## 10.5 Data Leak and Compliance Incident Response

Flow:

1. Detect: anomalous access/export/share alerts.
2. Contain: revoke access and freeze exports.
3. Assess: scope, classification, tenant impact.
4. Notify: compliance/legal/business owners.
5. Review: root cause and remediation plan.

Required evidence:

- `access_log.csv`, `export_event.json`, `incident_timeline.md`.

Notes:

- High-sensitivity data requires initial reporting within the L3 baseline window (see 6.7).
- All actions recorded under `incident_id`.
