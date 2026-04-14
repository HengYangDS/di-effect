---
Status: stable
Date: 2026-04-14
---

# Cross-Region and Lifecycle: Incident Response

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## GOV-10.05 Data Leak and Compliance Incident Response

Flow:

1. Detect: anomalous access/export/share alerts.
1. Contain: revoke access and freeze exports.
1. Assess: scope, classification, tenant impact.
1. Notify: compliance/legal/business owners.
1. Review: root cause and remediation plan.

Required evidence:

- `access_log.csv`, `export_event.json`, `incident_timeline.md`.

Notes:

- High-sensitivity data requires initial reporting within the L3 baseline window (per GOV-06.07 in
  [sla-sla-baselines.md](sla-sla-baselines.md)).
- All actions recorded under `incident_id`.