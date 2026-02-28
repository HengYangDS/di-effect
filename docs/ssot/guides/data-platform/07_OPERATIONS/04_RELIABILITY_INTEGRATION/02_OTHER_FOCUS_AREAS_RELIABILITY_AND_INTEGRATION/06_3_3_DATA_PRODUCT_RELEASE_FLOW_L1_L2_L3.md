# 3.3 Data Product Release Flow (L1/L2/L3)

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Make L1/L2/L3 release expectations explicit.

L1 (hot):

- Publish minute_base v0 + patch first; protect latency.
- Health score and SLA snapshot must be visible.

L2 (warm):

- Enrich within 1-5 minutes; carry patch version metadata.
- Quality and lineage checks must be complete.

L3 (cold/PIT):

- Finalize at T+0/T+1 with PIT reconcile evidence.
- Provide replay window and consistency report.

Notes:

- Tighten thresholds for gold datasets via `catalog.tier`.
- Default to no-go on any active P1 incident.
