# 10 Cross-Region and Lifecycle: Incident Response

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
