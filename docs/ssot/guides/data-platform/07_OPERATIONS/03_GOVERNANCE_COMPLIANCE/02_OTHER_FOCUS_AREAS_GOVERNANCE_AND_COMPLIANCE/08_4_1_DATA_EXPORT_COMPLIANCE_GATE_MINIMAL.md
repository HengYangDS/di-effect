# Data Export Compliance Gate (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Governance and
  Compliance](../02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE.md)

> **Goal**: Control external data exports with a consistent audit trail.

Minimum controls:

- Enforce `governance.classification` for export eligibility.
- Require approval and masking policy version.
- Record export events with `result_uri` and checksum.

Export event payload (example):

```json
{
  "event_type": "data_export",
  "dataset_id": "ds://fundamental/finance_quarterly",
  "owner": "team:data",
  "classification": "confidential",
  "mask_policy": "v2.1",
  "approved_by": "owner:security",
  "result_uri": "oss://export/finance_20260210",
  "ts": "2026-02-10T12:00:00Z"
}
```

Notes:

- External exports must be tied to approval events.
- Attach checksum and snapshot version when possible.
