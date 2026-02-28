# 5. Compliance Evidence Checklist

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE.md](../02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE.md)

> **Goal**: Provide a minimum evidence set for audits.

Checklist:

- Data classification registry entries for all datasets.
- Access logs for last 12 months.
- Audit sink health (`audit.degraded=0` in prod).
- Retention and deletion logs.

Notes:

- Evidence should be stored in immutable storage.
- Export in CSV or JSON for audit requests.
