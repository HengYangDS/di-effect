# 8.10 Chaos Drills and Fault Injection (Minimal)

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Validate RTO/RPO and alerting under controlled failures.

| Drill              | Fault             | Expected            | Evidence     |
| ------------------ | ----------------- | ------------------- | ------------ |
| Source outage      | stop primary feed | failover within SLA | drill report |
| Storage loss       | snapshot restore  | restore \<= RTO     | restore log  |
| Orchestrator stall | pause scheduler   | backlog alert       | incident log |

Notes:

- Run quarterly for gold-tier datasets.
- Record `drill_id`, `release.version`, and `ownership.team`.
